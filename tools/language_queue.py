"""Check one snapshot for contradictory lift readings across language versions."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import notice_languages as study


def compare(views):
    """Use one alert only. Labels, translations from other events and fallbacks are never inputs."""
    if not views or len({v["lang"].casefold() for v in views}) != len(views):
        raise ValueError("Missing or repeated language in a single event")
    passenger, affected = ({frozenset(v[k]) for v in views} for k in ("passenger", "affected"))
    missing = [v["lang"] for v in views if v["body"] and not v["heading"]]
    conflicts = sorted(set.union(set(), *passenger) & set.union(set(), *affected))
    reasons = []
    if conflicts:
        reasons.append("conflicting roles")
    if len(passenger) > 1:
        reasons.append("different alternatives")
    if missing:
        reasons.append("missing heading")
    if len(affected) > 1:
        reasons.append("different closures")
    return dict(reasons=reasons, conflicts=conflicts, missing=missing)


def event(key, views):
    check = compare(views)
    return dict(alert=key, views=views, **check)


def reconstruct(packet):
    # Rebuild the editor input without exposing the answer key to compare().
    rows = iter(packet)
    events = []
    for case in study.labels():
        views = []
        for v in case["views"]:
            item = next(rows, None)
            if item is None or item["sha256"] != v["sha256"]:
                raise ValueError("Wrong language or missing reading")
            passenger, affected = item["current"]
            views.append(dict(lang=v["lang"], heading=bool(v["heading"]), body=bool(v["body"]),
                              passenger=passenger, affected=affected))
        events.append(event(case["alert"], views))
    if next(rows, None) is not None:
        raise ValueError("Unexpected extra reading")
    return events


def translations(field):
    """Preserve exact language tags. Reject ambiguous fields before any results are printed."""
    values = {}
    for entry in field.translation:
        tag = entry.language.casefold()
        if tag in values or not entry.text.strip():
            raise ValueError("Blank text or repeated language, inspect the original")
        values[tag] = entry.text
    return values


def inspect_feed(blob):
    """Local GTFS-RT protobuf. No station-name joins, no network and no stored response."""
    nv = study.nv
    if nv.reader_digest() != nv.READER:
        raise ValueError("The reader changed")
    message = study.source.read(blob)
    reader = nv.panel.operators.VERSIONS["current"]
    weights = nv.field.p.reader.load()
    events, seen = [], set()
    for entry in message.entity:
        if not entry.HasField("alert"):
            continue
        if not entry.id or entry.id in seen:
            raise ValueError("Require one record per alert within the same snapshot")
        seen.add(entry.id)
        h, b = translations(entry.alert.header_text), translations(entry.alert.description_text)
        tags = sorted(h.keys() | b.keys())
        if not tags:
            raise ValueError("Alert contains no readable title or body")
        views = []
        for tag in tags:
            text = "\n".join(s for s in (h.get(tag), b.get(tag)) if s)
            if len(text) > 16000:
                raise ValueError("Long notice requires manual review")
            out = nv.field.w.extract(text, reader(text, weights))
            views.append(dict(lang=tag, heading=tag in h, body=tag in b,
                              passenger=out["passenger"], affected=out["affected"]))
        events.append(event(entry.id, views))
    return events


def audit(events):
    """Measure which gaps reach the queue after its decisions have been made."""
    counts = Counter()
    for ref, row in zip(study.labels(), events, strict=True):
        if ref["alert"] != row["alert"] or any(row[k] != v for k, v in compare(row["views"]).items()):
            raise ValueError("Mismatched event or flags")
        flagged = bool(row["reasons"])
        counts.update(events=1, flagged=int(flagged), conflicts=int(bool(row["conflicts"])),
                      missing_events=int(bool(row["missing"])), missing_titles=len(row["missing"]))
        for lab, view in zip(ref["views"], row["views"], strict=True):
            if lab["lang"] != view["lang"] or (view["heading"], view["body"]) != (
                    bool(lab["heading"]), bool(lab["body"])):
                raise ValueError("Check language alignment")
            counts["views"] += 1
            counts["absent_number"] += int(bool(set(ref["affected"]) - set(lab["printed"])))
            for key, actual, target in (("alternative", view["passenger"], ref["expected"]),
                                        ("closure", view["affected"], lab["printed"])):
                if set(actual) != set(target):
                    counts[key + "_errors"] += 1
                    counts[key + "_flagged"] += int(flagged)
    return dict(counts)


def build():
    packet = study.saved()
    groups = study.groups(packet)
    events = reconstruct(packet)
    return dict(events=events, counts=audit(events), metrics=groups)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--feed", type=Path, help="Local GTFS Realtime protobuf alert snapshot")
    args = parser.parse_args()
    if args.feed:
        rows = inspect_feed(args.feed.read_bytes())
        print(json.dumps(dict(alerts=len(rows), review=[r for r in rows if r["reasons"]]),
                         ensure_ascii=True, indent=2))
    else:
        data = build()
        print(data["counts"])
        for r in data["events"]:
            if r["reasons"]:
                print(r["alert"], ", ".join(r["reasons"]), *r["conflicts"])
    print("Inspect original notices. Agreement and a blank queue cannot confirm an accessible route.")


if __name__ == "__main__":
    main()
