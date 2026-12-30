"""Audit production against the committed first readings without overwriting them."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import relation_field as field
from tools import relation_study as study

w = field.w
REPORT = field.gate.DATA / "relations" / "document-retest.json"
VERSIONS = {"before": study.reader.predict_closures, "current": study.reader.predict_document}


def collect(folder, cases, first):
    # Reject any change in archived link predictions, including unlabeled examples.
    weights = study.reader.load()
    prior = study.archive(folder)
    old = json.loads(study.REPORT.read_bytes())
    if prior.keys() != old.keys():
        raise ValueError("Check capture inventory")
    for key, text in prior.items():
        current = study.reader.predict_document(text, weights)
        if study.project(current) != old[key][1]:
            raise ValueError("Historical link drift in "+key)
    fresh = list(field.p.check.captured(folder, field.FILENAME, cases))
    outputs = w.analyze(cases, VERSIONS, set(prior.values()), fresh)
    for k in outputs:
        item, original = outputs[k], first[k]
        if item["readings"]["before"] != original["readings"]["before"]:
            raise ValueError("Prior reader drift")
    return outputs


def verify(cases, first, saved):
    for k in first:
        a, b = first[k], saved[k]
        if a["length"] != b["length"] or a["readings"]["before"] != b["readings"]["before"]:
            raise ValueError("Retest diverged from frozen baseline")
    field.verify(cases, saved)
    field.stress(VERSIONS)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    if args.record and not args.captures:
        cli.error("Supply original passages")
    cases = field.locked()
    first = json.loads(field.RESULTS.read_bytes())
    if args.captures:
        observed = collect(args.captures, cases, first)
        if args.record:
            with REPORT.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(observed, out, indent=2)
                out.write("\n")
        if observed != json.loads(REPORT.read_bytes()):
            raise ValueError("Retest drift")
    print("Familiar examples only")
    verify(cases, first, json.loads(REPORT.read_bytes()))
