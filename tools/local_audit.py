"""Separate later diagnostics and known-text regressions from each first result."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import direction_study as directions
from tools import grounded_study as grounded
from tools import local_study as first
from tools.operator_check import extract, parity, RX, DATA

REPORT = DATA / "local-audit.json"
GROUPS = ("retest", "confirm", "extra", "transit", "final")


def read(path):
    return json.loads(path.read_bytes())


def rows_from_inputs():
    rows, checks = [], []
    for group in GROUPS:
        fixed = read(DATA / f"focused-{group}.json")["details"]
        for original, row in zip(grounded.samples(group), fixed, strict=True):
            text = original["text"]
            if first.sha(text) != row["sha256"]:
                raise ValueError("Text changed")
            current, spans = extract(text, RX)
            rows.append(dict(id=row["id"], sha256=row["sha256"], current=current))
            checks.append([text, spans])
    parity(checks)
    return rows


def calculate(rows):
    details = []
    for group in GROUPS:
        details.extend(read(DATA / f"focused-{group}.json")["details"])
    for row, update in zip(details, rows, strict=True):
        if (row["id"] != update["id"] or row["sha256"] != update["sha256"]
                or update["current"] != sorted(set(update["current"]))):
            raise ValueError("Check regression row")
        row["current"] = update["current"]
    alt = [dict(r, expected=grounded.ALTERNATE.get(r["id"], r["expected"])) for r in details]
    known = ("baseline", "current")
    # Post hoc comparison, never a new trial. All thresholds and the two
    # directions have already been inspected on these same examples.
    masked = read(directions.REPORT)["details"]
    for row in masked:
        row["entry_only"] = row["baseline"] or (["ENTER"] if row["model"] == ["ENTER"] else [])
    strict = [r for r in read(first.REPORT)["details"] if r["id"] != "notice-006"]
    return dict(known_primary=first.summarize(details, known),
                known_alternative=first.summarize(alt, known),
                direction_exploratory=first.summarize(masked, ("baseline", "entry_only")),
                initial_without_possible_overlap=first.summarize(strict),
                details=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", action="store_true")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record:
        with REPORT.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(calculate(rows_from_inputs()), out, indent=2)
            out.write("\n")
    saved = read(REPORT)
    if saved != calculate(rows_from_inputs() if args.inputs else saved["details"]):
        raise ValueError("Audit differs from the stored record")
    for group, values in saved.items():
        if group != "details":
            for key, scores in values["metrics"].items():
                print(group, key, scores["tp"], "correct", scores["fp"], "extra", scores["fn"], "missed")
    print("Verified", len(saved["details"]), "known-text regressions and two sensitivity checks")
