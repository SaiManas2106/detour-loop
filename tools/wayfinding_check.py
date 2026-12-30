"""Replay the first external location check. Only evidence coordinates leave the archive."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import operator_gate as gate, priority_check as p, where_lift

LABELS = gate.DATA / "assistance-wayfinding-sources.json"
FIRST = gate.DATA / "assistance-wayfinding-first.json"
FILENAME = "wayfinding-field-20261230.json"
VERSIONS = {"before": p.reader.predict_rotation, "now": p.reader.predict_locations}
EMBEDDED = gate.DATA / "assistance-wayfinding-overlap.json"


def screen(labels, ignored, *, unique_issuers=True):
    cases = json.loads(labels.read_bytes())
    history, patterns = gate.History(), set()
    for path in sorted(gate.DATA.glob("*.json")):
        if path.name.startswith(ignored):
            continue
        for item in gate.records(json.loads(path.read_bytes())):
            history.add(item)
            if isinstance(item.get("pattern"), str):
                patterns.add(item["pattern"])
    issuers = set()
    for row, check in zip(cases, gate.screen_batch(history, cases), strict=True):
        if (row["review"] != check["review"] or "repeated passage" in check["review"]
                or row["pattern"] in patterns or (unique_issuers and gate.key(row["agency"]) in issuers)
                or row["unnumbered"] != bool(row["landmark"])
                or row["unnumbered"] != ("place" in row)
                or set(row["affected"]) & set(row["expected"])):
            raise ValueError("Check source history, labels and templates")
        patterns.add(row["pattern"])
        issuers.add(gate.key(row["agency"]))
    return cases


def locked():
    cases = screen(LABELS, (LABELS.name, FIRST.name, "assistance-wayfinding-confirm", "assistance-wayfinding-closure"))
    if len(cases) != 13 or sum(r["unnumbered"] for r in cases) != 4:
        raise ValueError("The fixed set changed")
    return cases


def extract(text, output):
    highlights = output["description_spans"]
    places = [point["place"] for point in output.get("access_points", [])]
    if any(not (0 <= a < b <= len(text)) or not text[a:b].strip() for a, b in highlights + places):
        raise ValueError("Invalid source coordinates")
    return dict(passenger=sorted(set(output["model"])),
                affected=sorted({x["id"] for x in output["affected"]}),
                highlights=highlights, places=places)


def plain(text):
    return re.sub(r"\W+", "", unicodedata.normalize("NFKC", text).casefold())


def overlap(candidates, earlier):
    """Recover excerpts even when the previous item had extra paragraphs or markup."""
    comparisons = [(plain(t), p.audit.digest(t)) for t in sorted(earlier)]
    contained = {}
    for key, text in candidates:
        body = plain(text)
        if not body:
            raise ValueError("Empty passage")
        matches = [ref for previous, ref in comparisons if previous and
                   (body in previous or previous in body)]
        if matches:
            contained[key] = sorted(matches)
        comparisons.append((body, p.audit.digest(text)))
    return contained


def replay(cases, folder, versions=VERSIONS):
    earlier, _ = where_lift.earlier_texts(folder)
    inputs = list(p.check.captured(folder, FILENAME, cases))
    if overlap(inputs, earlier) != json.loads(EMBEDDED.read_bytes()):
        raise ValueError("Check shortened excerpts against earlier full passages")
    return analyze(cases, versions, earlier, inputs)


def analyze(cases, versions, earlier, inputs):
    weights, packet = p.reader.load(), {}
    seen = {p.template(t) for t in earlier}
    for row, (key, text) in zip(cases, inputs, strict=True):
        if row["pattern"] in seen or p.template(text) != row["pattern"]:
            raise ValueError("Check masked template")
        if "place" in row and p.audit.digest(text[slice(*row["place"])]) != row["landmark"]:
            raise ValueError("Check exact distinguishing location")
        seen.add(row["pattern"])
        packet[key] = dict(digest=row["sha256"], length=len(text), readings={
            name: extract(text, fn(text, weights)) for name, fn in versions.items()})
    return packet


def counts(row, out):
    tally = Counter(n=1)
    for field, role in (("expected", "passenger"), ("affected", "affected")):
        actual, expected = set(out[role]), set(row[field])
        tally[role + "_correct"] = len(actual & expected)
        tally[role + "_extra"] = len(actual - expected)
        tally[role + "_missed"] = len(expected - actual)
    needed = row["unnumbered"]
    hit = False
    if needed:
        a, b = row["place"]
        hit = row["place"] in out["places"] and any(i <= a and j >= b for i, j in out["highlights"])
    tally.update(needed=int(needed), exact=int(hit), highlight=int(needed and bool(out["highlights"])),
                 extra_prompt=int(not needed and bool(out["highlights"] or out["places"])))
    return tally


def cohort(row):
    if row["src"] == "direct" and not row["review"]:
        return "operator"
    if row["review"] == ["outside direct operator outages"]:
        return "other"
    return "familiar"


def verify(cases, packet, versions=VERSIONS):
    if list(packet) != [q["id"] for q in cases]:
        raise ValueError("Wrong versions or passages")
    excluded = json.loads(EMBEDDED.read_bytes())
    if not excluded.keys() <= packet.keys() or not all(excluded.values()):
        raise ValueError("Check overlapping passages")
    summary = {k: {v: Counter() for v in versions} for k in ("operator", "other", "familiar", "excluded")}
    for row in cases:
        item = packet[row["id"]]
        if item["digest"] != row["sha256"] or set(item["readings"]) != versions.keys():
            raise ValueError("Wrong source or endpoint")
        for version, out in item["readings"].items():
            if any(not 0 <= a < b <= item["length"] for a, b in out["highlights"] + out["places"]):
                raise ValueError("Check offsets")
            group = "excluded" if row["id"] in excluded else cohort(row)
            summary[group][version].update(counts(row, out))
    return summary


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true")
    cli.add_argument("--retest", action="store_true", help="Separate familiar replay with the later reader")
    args = cli.parse_args()
    if args.retest and (args.record or not args.captures):
        cli.error("Supply original inputs and keep the first reading intact")
    if args.record and not args.captures:
        cli.error("Use original excerpts to record results")
    cases = locked()
    if args.retest:
        updated = {"retest": p.reader.predict_wayfinding}
        current = replay(cases, args.captures, updated)
        for group, versions in verify(cases, current, updated).items():
            print(group, dict(versions["retest"]))
        sys.exit(0)
    if args.captures:
        observed = replay(cases, args.captures)
        if args.record:
            with FIRST.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(observed, out, indent=2)
                out.write("\n")
        if observed != json.loads(FIRST.read_bytes()):
            raise ValueError("Preserve the first readings and report any retest separately")
    for group, versions in verify(cases, json.loads(FIRST.read_bytes())).items():
        for key, tally in versions.items():
            print(group, key, dict(tally))
