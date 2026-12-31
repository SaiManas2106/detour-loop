"""Verify the third service-alert screen and two supplemental groups without prediction."""
from collections import Counter
import argparse
from hashlib import sha256
import html
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import alert_search as previous, rouen_review as rouen

field = rouen.nv.field
PLAN = ROOT / "docs" / "field-loss-plan.md"
INDEX = previous.MANIFEST.with_name("copy-sources.json")
LABELS = INDEX.with_name("copy-labels.json")
READINGS = INDEX.with_name("copy-readings.json")
MORE = re.compile(r"hiss|výtah|vytah|výťah|fahrst[uü]hl|elevador|igogail|hebebühne|nostolava|"
                  r"aufzu[eü]g|升降|asans|лифт", re.I)
TORONTO = "tld-6879-sa"
FACILITIES = "Akademiska Hus"


def feed_ids():
    ids = re.findall(r"\b(?:tdg|mdb|tld)-\d+(?:-sa)?\b", PLAN.read_text(encoding="utf-8"))
    if (len(ids) != 22 or len(set(ids)) != 22 or
            set(ids).intersection(previous.IDS + previous.first.IDS)):
        raise ValueError("Check feed selection and duplicates")
    return ids


def candidates(entries):
    """Do not key a feed by event ID. A duplicate could hide a second alert."""
    found, words, keys = [], set(), Counter()
    for pos, event, effect, variants in entries:
        keys[event] += 1
        words.update(variants)
        if effect == "ACCESSIBILITY_ISSUE" or any(
                any(pattern.search(v) for pattern in
                    (previous.first.WORDS, previous.first.feed.LIFT, previous.TERMS, MORE))
                for v in variants):
            found.append((pos, variants))
    return dict(alerts=keys.total(), repeated=keys.total() - len(keys), distinct=len(words),
                selected=len(found), variants=sum(len(v) for _, v in found)), found


def decoded(blob):
    # Avoid loading tens of thousands of irrelevant trip updates into dictionaries.
    from google.protobuf.json_format import MessageToDict
    from google.transit.gtfs_realtime_pb2 import FeedMessage
    message = FeedMessage.FromString(blob)
    if not message.IsInitialized():
        raise ValueError("Incomplete GTFS snapshot")
    alerts = ((index, item.id, item.alert.Effect.Name(item.alert.effect),
               list(previous.first.feed.renderings(MessageToDict(item.alert))))
              for index, item in enumerate(message.entity) if item.HasField("alert"))
    summary, chosen = candidates(alerts)
    return dict(summary, entities=len(message.entity)), chosen


def audit(folder):
    previous.eligible(folder / "mobility60.csv")
    records, toronto = [], []
    for key in feed_ids():
        path = folder / "notice62" / (key + ".pb")
        meta = json.loads(path.with_suffix(".json").read_bytes())
        if key != meta["id"]:
            raise ValueError("Wrong service receipt")
        row = dict(id=key, retrieved=meta["at"])
        records.append(row)
        if "error" in meta:
            if path.exists() or meta["status"] not in (404, 504):
                raise ValueError("Unexpected capture")
            row["failed"] = meta["status"]
            continue
        blob = path.read_bytes()
        if sha256(blob).hexdigest() != meta["sha256"]:
            raise ValueError("Changed capture")
        info, chosen = decoded(blob)
        row.update(info, capture=meta["sha256"], matches=[
            [index, [field.p.audit.digest(s) for s in variants]] for index, variants in chosen])
        if key == TORONTO:
            for _, variants in chosen:
                text, = variants
                toronto.append(text)
    return records, toronto


def totals(records):
    if [r["id"] for r in records] != feed_ids():
        raise ValueError("Check plan")
    counts = Counter()
    for r in records:
        if "failed" in r:
            counts["failures"] += 1
            continue
        if not (0 <= r["selected"] <= r["alerts"] <= r["entities"]
                and len(r["matches"]) == r["selected"]
                and len({i for i, _ in r["matches"]}) == r["selected"]
                and sum(len(texts) for _, texts in r["matches"]) == r["variants"]):
            raise ValueError("Check counts")
        counts["readable"] += 1
        counts["empty"] += int(r["alerts"] == 0)
        counts.update({k: r[k] for k in ("entities", "alerts", "distinct", "repeated", "selected", "variants")})
    return dict(counts)


def clean(text):
    return " ".join(html.unescape(re.sub(r"<[^>]*>", "", text)).split())


def article(page):
    section = page.split('data-controller="RichText"')[1].split("</div>", 1)[0]
    return [clean(x) for x in re.findall(r"<p\b[^>]*>(.*?)</p>", section, re.S)]


def campus(folder):
    def page(name):
        return (folder / "copy62" / (name + ".html")).read_text(encoding="utf-8-sig")

    paragraphs = article(page("frescati"))
    updates = [[]]
    for part in paragraphs:
        if re.fullmatch(r"[- ]+", part):
            updates.append([])
        else:
            updates[-1].append(part)
    if list(map(len, updates)) != [3, 4, 1]:
        raise ValueError("Check the three dated updates before extracting wording")
    restored, alternative, outage = ("\n".join(section) for section in updates)
    articles = re.findall(r"<article\b.*?</article>", page("norr"), re.S)
    goods, lifts = [card for card in articles if "hiss" in card.casefold()]
    if 'issues/5145/' not in goods:
        raise ValueError("Check the linked freight notice")
    card = [clean(re.search(r'__' + part + r'">(.*?)</p>', lifts, re.S)[1]) for part in ("headline", "text")]
    freight = page("freight")
    title = clean(re.search(r"<h1\b[^>]*>(.*?)</h1>", freight, re.S)[1])
    return [outage, alternative, restored, "\n".join(card), "\n".join([title, *article(freight)])]


def supplements(folder, toronto):
    cases = []
    references = [
        ("sep-6", "frescati", "en", [], ["87"]),
        ("sep-17", "frescati", "en", ["86"], ["87"]),
        ("oct-25", "frescati", "en", [], []),
        ("norr", "norr", "sv", ["H6A"], ["H6B"]),
        ("goods", "freight", "sv", [], []),
        ("museum", TORONTO, "en", [], ["2Y1L"]),
        ("forest", TORONTO, "en", [], ["ELV02-B"]),
        ("cedarvale", TORONTO, "en", [], ["06-ELV-B"]),
    ]
    inputs = []
    for (key, source, lang, proposed, down), text in zip(references, campus(folder) + toronto, strict=True):
        if not all(code in text for code in proposed + down):
            raise ValueError("Check original code identity")
        if source == TORONTO:
            url = "https://bustime.ttc.ca/gtfsrt/alerts"
            issuer, group = "Toronto Transit Commission", "operator-outage"
        else:
            url = json.loads((folder / "copy62" / (source + ".json")).read_bytes())["url"]
            issuer, group = FACILITIES, "facilities"
        inputs.append((key, text))
        cases.append(dict(id=key, agency=issuer, group=group, lang=lang, url=url, expected=proposed,
                          affected=down, sha256=field.p.audit.digest(text), pattern=field.p.template(text),
                          normalized=field.p.audit.role_audit.fingerprint(dict(text=text))))
    return cases, inputs


def screen(cases, inputs, folder):
    gate = field.gate
    history = gate.History()
    for path in gate.DATA.rglob("*.json"):
        if path not in (LABELS, READINGS):
            for row in gate.records(json.loads(path.read_bytes())):
                history.add(row)
    if {gate.key("Akademiska Hus AB"), gate.key(FACILITIES)} & history.operators:
        raise ValueError("Campus operator previously seen")
    flags = gate.screen_batch(history, cases)
    prior = rouen.previous.previous_passages(folder)
    for packet, archived in ((rouen.previous, rouen.previous.sources(folder)), (rouen, rouen.inputs(folder))):
        for ref, (key, text) in zip(packet.locked(), archived, strict=True):
            if key != ref["id"] or field.p.audit.digest(text) != ref["sha256"]:
                raise ValueError("Check original alerts")
            prior.add(text)
    if len(prior) != 2898:
        raise ValueError("Check prior history")
    _, controls = previous.audit(folder)
    prior.update(controls.values())
    overlaps = field.w.overlap(inputs, prior)
    patterns = {field.p.template(t) for t in prior}
    for ref, flag in zip(cases, flags, strict=True):
        if ref["agency"] == FACILITIES and (flag["review"] != ["outside direct operator outages"]
                or ref["id"] in overlaps or ref["pattern"] in patterns):
            raise ValueError("Check earlier exposures and templates")
        patterns.add(ref["pattern"])
    return flags, overlaps


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    opt = cli.parse_args()
    saved = json.loads(INDEX.read_bytes())
    if opt.captures:
        feeds, toronto = audit(opt.captures)
        cases, inputs = supplements(opt.captures, toronto)
        if saved != feeds or cases != json.loads(LABELS.read_bytes()):
            raise ValueError("Recheck the captured sources")
        screen(cases, inputs, opt.captures)
    print("Third feed search", totals(saved))
