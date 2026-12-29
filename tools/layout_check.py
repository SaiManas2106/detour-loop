"""Check table membership, access and exact locations separately from numbered lifts."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import notice_layout_cases
from tools.group_check import check, audit, reader

VERSIONS = (("before", reader.predict_groups), ("current", reader.predict_layout))
HISTORY = ("windows29.json", "revision29.json", "qualification29.json", "access29.json",
           "passenger29.json", "contexts29.json")


def evaluate(rows, scores, title):
    for name, result in scores.items():
        if [r["id"] for r in rows] != [p["id"] for p in result]:
            raise ValueError("Check passage order")
        m = check.measure(rows, result)
        tp, fp, fn = [m[k] for k in ("correct", "extra", "missed")]
        positives = [set(y["expected"]) == set(out["recommendations"])
                     for y, out in zip(rows, result) if y["expected"]]
        print(title, name, m, "complete", sum(positives), "of", len(positives),
              "precision", tp / (tp + fp) if tp + fp else None,
              "recall", tp / (tp + fn) if tp + fn else None)
    check.compare(rows, scores)
    for r, old, new in zip(rows, scores["before"], scores["current"], strict=True):
        for role in ("goods", "staff"):
            correct = {p["id"] for p in old[role]} & set(r.get(role, []))
            if correct - {p["id"] for p in new[role]}:
                raise ValueError("Lost a correct purpose label in " + r["id"])


def subset(rows, scores, name, include):
    indices = [i for i, row in enumerate(rows) if include(row)]
    if indices:
        evaluate([rows[i] for i in indices], {k: [v[i] for i in indices] for k, v in scores.items()}, name)
    else:
        print(name, "No cases")


def run(fresh=False, folder=None, history=None):
    rows = check.fresh(groups=not fresh, layout=fresh)
    scores = audit.read("assistance-layout-" + ("results" if fresh else "retest"))
    if folder:
        src = "layout29.json" if fresh else "groups29.json"
        if check.replay(rows, folder, src, VERSIONS) != scores:
            raise ValueError("Check replay of " + src)
    evaluate(rows, scores, "All sources" if fresh else "Development")
    if fresh:
        subset(rows, scores, "New publishers, mixed", lambda r: r["section"] not in ("prior", "related"))
        for section in sorted({r["section"] for r in rows}):
            subset(rows, scores, section, lambda r: r["section"] == section)
        subset(rows, scores, "New direct operators with numbered alternatives",
               lambda r: r["section"] == "new" and bool(r["expected"]))
        return
    if audit.read("assistance-groups-results")["current"] != scores["before"]:
        raise ValueError("Historical scores changed")
    evaluate(*check.synthetic(notice_layout_cases.cases, VERSIONS), "Authored")
    for make in (check.bench.access_cases.cases, check.passenger_cases.cases):
        sample, results = check.synthetic(make, VERSIONS)
        check.compare(sample, results)
        if results["current"] != results["before"]:
            raise ValueError("Previous access or passenger control changed")
    if history:
        files, texts = check.archived(history, HISTORY)
        weights = reader.load()
        changes = sum(reader.predict_groups(t, weights) != reader.predict_layout(t, weights) for t in texts)
        print(files, "files", len(texts), "distinct earlier texts", changes, "differences")
        if changes:
            raise ValueError("Review earlier archive changes")
    for version, data in check.boston(VERSIONS).items():
        print("Boston", version, data["correct"], "correct", data["warnings"], "warnings")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--history", type=Path)
    cli.add_argument("--fresh", action="store_true")
    args = cli.parse_args()
    run(args.fresh, args.captures, args.history)
