"""Inspect a saved GTFS Realtime or SEPTA elevator snapshot locally."""
import argparse
from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

LIFT = re.compile(r"\b(?:lifts?|elevators?|ascenseurs?|ascenso(?:r|res)|ascensors?|elevador(?:es)?|"
                  r"asc\.?(?=\s*\d)|igogailu\w*|aufz[uü]g\w*|ascensor[ei])\b|🛗", re.I)
SCOPE = re.compile(
    r"\b(?:(?P<track>v[ií]as?|tracks?|platforms?|quais?|voies?|and[eé]n(?:es)?)|"
    r"(?P<lift>lifts?|elevators?|ascenseurs?|ascensor(?:es)?|asc))"
    r"\s*(?:n[o°º]\.?\s*|#\s*)?(?P<ids>\d{1,5}(?:\s*(?:,|/|&|y|e|i|et|and|or|o)\s*\d{1,5})*)"
    r"(?![\w:-])",re.I)


def scope(text):
    """Compare explicit number groups by role. A track never becomes an equipment ID."""
    result = set()
    for hit in SCOPE.finditer(unicodedata.normalize("NFKC",text)):
        role = "track" if hit["track"] else "lift"
        result.update(role+" "+v for v in re.findall(r"\d+",hit["ids"]))
    return sorted(result)


def translations(alert, camel, snake):
    field = alert.get(camel,alert.get(snake,{}))
    entries = field.get("translation",[])
    for item in entries:
        if not isinstance(item.get("text"),str):
            raise ValueError("Invalid translation")
        yield item.get("language",""),item["text"]


def renderings(alert):
    # Use occurrence order within a language. Multiple entries can share a tag.
    titles = list(translations(alert,"headerText","header_text"))
    bodies = list(translations(alert,"descriptionText","description_text"))
    by_language = defaultdict(deque)
    for lang,text in titles:
        by_language[lang].append(text)
    for lang,text in bodies:
        candidates = by_language[lang]
        title = candidates.popleft() if candidates else ""
        yield "\n".join(x for x in (title,text) if x)
    for rest in by_language.values():
        yield from rest


def decode(raw, binary):
    if not binary:
        return json.loads(raw)
    try:
        from google.protobuf.json_format import MessageToDict
        from google.protobuf.message import DecodeError
        from google.transit.gtfs_realtime_pb2 import FeedMessage
    except ImportError as exc:
        raise ValueError("Binary input needs gtfs-realtime-bindings. JSON works offline without it.") from exc
    try:
        message = FeedMessage.FromString(raw)
    except DecodeError as exc:
        raise ValueError("Invalid GTFS Realtime data") from exc
    if not message.IsInitialized():
        raise ValueError("Incomplete GTFS Realtime input")
    return MessageToDict(message)


def parse(obj):
    if "results" in obj and "elevators_out" in obj.get("meta",{}):
        records = obj["results"]
        if len(records) != obj["meta"]["elevators_out"]:
            raise ValueError("Incomplete elevator list")
        return obj["meta"]["updated"], {
            str(i):["\n".join(r[k] for k in ("line","station","elevator","message"))]
            for i,r in enumerate(records,1)}
    header = obj["header"]
    if header.get("incrementality","FULL_DATASET") not in ("FULL_DATASET",0):
        raise ValueError("A differential feed needs its base snapshot")
    if not header.get("gtfsRealtimeVersion",header.get("gtfs_realtime_version")):
        raise ValueError("Missing GTFS Realtime version")
    records = {}
    for entry in obj.get("entity",[]):
        key = entry["id"]
        if not key or entry.get("isDeleted",entry.get("is_deleted")):
            raise ValueError("Missing or deleted alert ID")
        if "alert" not in entry:
            raise ValueError("Use a service-alert feed")
        records.setdefault(key,[]).extend(renderings(entry["alert"]))
    return int(header["timestamp"]), records


def collect(path):
    if not path.is_file() or path.stat().st_size>24_000_000:
        raise ValueError("Use a local snapshot up to 24 MB")
    raw = path.read_bytes()
    obj = decode(raw,path.suffix.lower() in (".pb",".bin"))
    at,records = parse(obj)
    structured = "elevators_out" in obj.get("meta",{})
    selected = {k:v for k,v in records.items() if structured or any(LIFT.search(s) for s in v)}
    return dict(timestamp=at,sha256=hashlib.sha256(raw).hexdigest(),
                total=len(obj.get("entity",records)),unique=len(records),selected=selected)


def check(versions,reader,weights):
    rows = []
    for text in versions:
        result = reader.predict(text,weights)
        rows.append(dict(sha256=hashlib.sha256(text.encode()).hexdigest(),
                         scope=scope(text),recommended=sorted(set(result["model"])),
                         conflict=bool(result["conflicts"] or set(result["model"]).intersection(
                         m["id"] for m in result.get("maintenance",[]))),updated=bool(result["update_spans"])))
        if result.get("goods"):
            rows[-1]["goods"]=True
        if result.get("paths") or result.get("condition_spans"):
            rows[-1]["conditions"]=True
    if not rows:
        raise ValueError("Missing passenger text")
    return dict(versions=rows,scope_changed=any(r["scope"]!=rows[0]["scope"] for r in rows),
                recommendations_changed=any(r["recommended"]!=rows[0]["recommended"] for r in rows))


def review(snapshot,reader):
    weights = reader.load()
    checked = []
    for key,versions in snapshot["selected"].items():
        item = check(versions,reader,weights)
        reasons = []
        if item["scope_changed"]:
            reasons.append("Compare track or equipment numbers across entries")
        if item["recommendations_changed"]:
            reasons.append("Different recommended IDs")
        if any(r.get("goods") for r in item["versions"]):
            reasons.append("Separate goods handling from passenger instructions")
        if any(r.get("conditions") for r in item["versions"]):
            reasons.append("Keep directions separate and verify access conditions")
        if any(r["conflict"] or r["updated"] for r in item["versions"]):
            reasons.append("Check conflicting or revised advice")
        checked.append(dict(id=key,reasons=reasons,**item))
    return dict(timestamp=snapshot["timestamp"],sha256=snapshot["sha256"],
                records=snapshot["total"],distinct_ids=snapshot["unique"],lift_matches=len(checked),
                compare_first=sum(bool(r["reasons"]) for r in checked),
                caution="Historical wording only. Verify each source. Silence cannot establish service.",
                items=sorted(checked,key=lambda i:not i["reasons"]))


def main():
    import assistance_review
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot",type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(review(collect(args.snapshot),assistance_review),indent=2))
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as err:
        parser.exit(2,f"Cannot review this snapshot ({err}).\n")


if __name__=="__main__":
    main()
