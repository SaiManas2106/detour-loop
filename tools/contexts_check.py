"""Follow-up with an untouched source batch, retaining all prior versions."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import passenger_check as check
from tools.passenger_check import reader, regional, audit

VERSIONS = (("before", reader.predict_scoped), ("current", reader.predict_context))


def transfer(rows, scores):
    indices = [i for i, row in enumerate(rows) if row["section"] not in ("prior", "related")]
    return [rows[i] for i in indices], {k: [v[i] for i in indices] for k, v in scores.items()}


def run(fresh=False, folder=None, history=None):
    rows = check.fresh(followup=fresh)
    scores = audit.read("assistance-contexts-" + ("results" if fresh else "retest"))
    if folder:
        source = "contexts29.json" if fresh else "passenger29.json"
        if check.replay(rows, folder, source, VERSIONS) != scores:
            raise ValueError("Check replay of " + source)
    check.report(rows, scores, "All including known operator" if fresh else "Development")
    if fresh:
        check.report(*transfer(rows, scores), "Mixed transfer")
        for name, result in scores.items():
            for section in sorted({r["section"] for r in rows}):
                group = [(r, o) for r, o in zip(rows, result, strict=True) if r["section"] == section]
                counts = regional.measure(group)
                print(section, name, counts["n"], "passages", counts["correct"], "correct",
                      counts["extra"], "extra", counts["missed"], "missed", "precision",
                      counts["precision"], "recall", counts["recall"])
        return

    if audit.read("assistance-passenger-results")["current"] != scores["before"]:
        raise ValueError("First-pass evidence changed")
    for make in (check.bench.access_cases.cases, check.passenger_cases.cases):
        sample, results = check.synthetic(make, VERSIONS)
        check.compare(sample, results)
        if check.measure(sample, results["current"]) != check.measure(sample, results["before"]):
            raise ValueError("Prior controlled result changed")
    if folder:
        for batch, filename in ((check.earlier(), "access29.json"), (check.bench.earlier(), "qualification29.json")):
            saved = check.replay(batch, folder, filename, VERSIONS)
            if saved["before"] != saved["current"]:
                raise ValueError("Earlier passage reading changed")
    if history:
        count, samples = check.archived(history, ("windows29.json", "revision29.json", "qualification29.json", "access29.json"))
        weights = reader.load()
        diffs = sum(reader.predict_scoped(t, weights) != reader.predict_context(t, weights) for t in samples)
        print(count, "files", len(samples), "distinct earlier texts", diffs, "differences")
        if diffs:
            raise ValueError("Review archive differences")
    for version, data in check.boston(VERSIONS).items():
        print("Boston", version, data["correct"], "correct", data["warnings"], "warnings")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--history", type=Path)
    cli.add_argument("--fresh", action="store_true")
    args = cli.parse_args()
    run(args.fresh, args.captures, args.history)
