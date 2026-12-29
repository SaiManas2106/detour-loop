"""Reproduce the second round without relabelling earlier aliases."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import role_cases
from tools.layout_check import HISTORY, audit, check, evaluate, notice_layout_cases, reader, subset

VERSIONS = (("before", reader.predict_layout), ("current", reader.predict_roles))


def archive(folder):
    count, samples = check.archived(folder, HISTORY + ("groups29.json",))
    weights = reader.load()
    changes = 0
    for s in samples:
        old, new = [fn(s, weights) for _, fn in VERSIONS]
        if old == new:
            continue
        changes += 1
        for key in ("model", "affected", "staff", "goods", "condition_spans", "access_points"):
            if any(item not in new.get(key, []) for item in old.get(key, [])):
                raise ValueError(f"Review historical {key} loss")
        print("Changed archived passage", audit.digest(s), sorted(
            k for k in set(old) | set(new) if old.get(k) != new.get(k)))
    print(count, "files", len(samples), "distinct earlier texts", changes, "differences")


def run(fresh=False, folder=None, history=None):
    rows = check.fresh(layout=not fresh, roles=fresh)
    scores = audit.read("assistance-roles-" + ("results" if fresh else "retest"))
    if folder:
        src = "role-followup29.json" if fresh else "layout29.json"
        if check.replay(rows, folder, src, VERSIONS) != scores:
            raise ValueError("Check replay of " + src)
    evaluate(rows, scores, "All sources" if fresh else "Development")
    if fresh:
        def unseen(r):
            return r["section"] not in ("prior", "related") and not (
                set(r["review"]) - {"outside direct operator outages"})

        subset(rows, scores, "New publishers, mixed", unseen)
        subset(rows, scores, "New, originals checked", lambda r: unseen(r) and r["src"] != "indexed")
        subset(rows, scores, "New, indexed", lambda r: unseen(r) and r["src"] == "indexed")
        for section in sorted({r["section"] for r in rows}):
            subset(rows, scores, section, lambda r: r["section"] == section)
        subset(rows, scores, "New direct operators with numbered alternatives",
               lambda r: r["section"] == "new" and bool(r["expected"]))
        return
    if audit.read("assistance-layout-results")["current"] != scores["before"]:
        raise ValueError("First follow-up changed")
    evaluate(*check.synthetic(role_cases.cases, VERSIONS), "Authored")
    for make in (check.bench.access_cases.cases, check.passenger_cases.cases, notice_layout_cases.cases):
        sample, results = check.synthetic(make, VERSIONS)
        check.compare(sample, results)
        if results["current"] != results["before"]:
            raise ValueError("Prior control changed")
    if history:
        archive(history)
    for version, data in check.boston(VERSIONS).items():
        print("Boston", version, data["correct"], "correct", data["warnings"], "warnings")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--history", type=Path)
    cli.add_argument("--fresh", action="store_true")
    args = cli.parse_args()
    run(args.fresh, args.captures, args.history)
