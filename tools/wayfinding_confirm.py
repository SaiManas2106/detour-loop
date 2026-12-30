"""Score post-revision location evidence on a separate, locked set."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import wayfinding_check as w

p, gate = w.p, w.gate
LABELS = gate.DATA / "assistance-wayfinding-confirm.json"
RESULTS = gate.DATA / "assistance-wayfinding-confirm-first.json"
FILENAME = "wayfinding-confirm-20261230.json"
VERSIONS = {**w.VERSIONS, "later": p.reader.predict_wayfinding}


def locked():
    cases = w.screen(LABELS, (LABELS.name, RESULTS.name, "assistance-wayfinding-closure"))
    if (len(cases) != 7 or sum(r["unnumbered"] for r in cases) != 5
            or any(r["expected"] or r["affected"] or r["src"] != "direct" for r in cases)):
        raise ValueError("Check locked confirmation cases")
    return cases


def replay(cases, folder):
    prior, _ = w.where_lift.earlier_texts(folder)
    prior.update(t for _, t in p.check.captured(folder, w.FILENAME, w.locked()))
    fresh = list(p.check.captured(folder, FILENAME, cases))
    if w.overlap(fresh, prior):
        raise ValueError("Repeated material")
    return w.analyze(cases, VERSIONS, prior, fresh)


def verify(cases, packet):
    if list(packet) != [q["id"] for q in cases]:
        raise ValueError("Unexpected group")
    for row in cases:
        item = packet[row["id"]]
        if item["digest"] != row["sha256"] or set(item["readings"]) != VERSIONS.keys():
            raise ValueError("Check readers and source")
        print(row["id"], w.cohort(row), row["group"])
        for version, out in item["readings"].items():
            if any(not 0 <= a < b <= item["length"] for a, b in out["highlights"] + out["places"]):
                raise ValueError("Check source coordinates")
            c = w.counts(row, out)
            print(version, "highlight", c["highlight"], "exact", c["exact"], "/", c["needed"],
                  "extra prompts", c["extra_prompt"], "extra IDs", c["passenger_extra"] + c["affected_extra"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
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
    verify(cases, json.loads(RESULTS.read_bytes()))
