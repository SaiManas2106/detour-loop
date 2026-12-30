"""Keep ferry outages, venue directions and prior networks separate."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import closure_edits, wayfinding_check as w

p, gate = w.p, w.gate
LABELS = gate.DATA / "assistance-wayfinding-closure.json"
RESULTS = gate.DATA / "assistance-wayfinding-closure-first.json"
FILENAME = "closure-field-20261230.json"
VERSIONS = closure_edits.VERSIONS


def locked():
    cases = w.screen(LABELS, (LABELS.name, RESULTS.name, "assistance-wayfinding-closure-transfer"), unique_issuers=False)
    direct = [r for r in cases if w.cohort(r) == "operator"]
    if (len(cases) != 15 or len({gate.key(r["agency"]) for r in cases}) != 14
            or len(direct) != 3 or len({r["agency"] for r in direct}) != 2
            or any(r["src"] != "direct" for r in cases)
            or sum(r["unnumbered"] for r in cases) != 7
            or sum(len(r["expected"]) for r in direct) != 2
            or sum(len(r["affected"]) for r in direct) != 1):
        raise ValueError("Check locked closure cases")
    return cases


def replay(cases, folder):
    prior, _ = closure_edits.earlier(folder)
    fresh = list(p.check.captured(folder, FILENAME, cases))
    if w.overlap(fresh, prior):
        raise ValueError("Repeated material")
    return w.analyze(cases, VERSIONS, prior, fresh)


def verify(cases, packet):
    if list(packet) != [q["id"] for q in cases]:
        raise ValueError("Unexpected group")
    totals = defaultdict(Counter)
    for row in cases:
        item = packet[row["id"]]
        if item["digest"] != row["sha256"] or set(item["readings"]) != VERSIONS.keys():
            raise ValueError("Check readers and source")
        first = item["readings"]["before"]
        for version, out in item["readings"].items():
            if any(not 0 <= a < b <= item["length"] for a, b in out["highlights"] + out["places"]):
                raise ValueError("Check source coordinates")
            c = w.counts(row, out)
            if row["expected"]:
                # Numbered alternatives are outside the unnumbered control set.
                c["extra_prompt"] = 0
            c["controls"] = int(not row["unnumbered"] and not row["expected"])
            for field, role in (("expected", "passenger"), ("affected", "affected")):
                c[role + "_lost"] = len((set(row[field]) & set(first[role])) - set(out[role]))
            c["place_lost"] = int(w.counts(row, first)["exact"] and not c["exact"])
            group = w.cohort(row)
            totals[group, version].update(c)
            if group == "operator":
                totals[row["agency"], version].update(c)
            print(row["id"], version, "passenger", out["passenger"], "affected", out["affected"],
                  "highlight", c["highlight"], "exact", c["exact"], "/", c["needed"],
                  "extra prompts", c["extra_prompt"])
    return totals


def check_holds(cases, folder):
    """Post-score safety probe. A generic hold earns no credit for understanding the text."""
    from notice_demo import inspect
    samples = dict(p.check.captured(folder, FILENAME, cases))
    proposals = {
        "mukilteo": [f"Use elevator {unit}." for unit in ("1", "2", "3", "7")],
        "seattle-east": ["Use the elevators on the east side.",
                         "Use the elevators on the south side.", "Use the elevators."],
    }
    for key, drafts in proposals.items():
        statuses = Counter()
        for draft in drafts:
            result = inspect(samples[key], draft)["prose"]
            if not result or not result["hold"]:
                raise ValueError(f"{key} must remain subject to human review")
            statuses[result["status"]] += 1
        print(key, len(drafts), "fictional drafts held", dict(statuses))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true")
    cli.add_argument("--drafts", action="store_true", help="Check review holds after scoring")
    args = cli.parse_args()
    if args.drafts and (not args.captures or args.record):
        cli.error("Use --drafts with saved captures after the first readings are recorded")
    if args.record and not args.captures:
        cli.error("Use original excerpts to record results")
    cases = locked()
    if args.captures:
        observed = replay(cases, args.captures)
        if args.record:
            with RESULTS.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(observed, out, indent=2)
                out.write("\n")
        if observed != json.loads(RESULTS.read_bytes()):
            raise ValueError("First output changed")
    for group, stats in verify(cases, json.loads(RESULTS.read_bytes())).items():
        print(group, dict(stats))
    if args.drafts:
        check_holds(cases, args.captures)
