"""Replay the grouped-ID change separately from the prior two dated snapshots."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.contexts_check import check, audit, reader, transfer

VERSIONS = (("before", reader.predict_context), ("current", reader.predict_groups))


def full_round(rows, results, folder):
    """Keep the original baseline and measure completeness per positive passage."""
    outputs = dict(before=audit.read("assistance-groups-baseline"), current=results["current"])
    if folder:
        original = (("before", reader.predict_before_purpose),)
        if check.replay(rows, folder, "groups29.json", original)["before"] != outputs["before"]:
            raise ValueError("Check original baseline")
    for version, observations in outputs.items():
        if [r["id"] for r in rows] != [o["id"] for o in observations]:
            raise ValueError("Passage order mismatch")
        positive = [(set(r["expected"]), set(o["recommendations"]))
                    for r, o in zip(rows, observations) if r["expected"]]
        print(version, sum(a == b for a, b in positive), "complete of", len(positive), "positive passages")
    check.report(rows, outputs, "Full round")
    return outputs


def run(fresh=False, folder=None, history=None):
    rows = check.fresh(followup=True, groups=fresh)
    scores = audit.read("assistance-groups-" + ("results" if fresh else "retest"))
    if folder:
        source = "groups29.json" if fresh else "contexts29.json"
        if check.replay(rows, folder, source, VERSIONS) != scores:
            raise ValueError("Check replay of " + source)
    check.report(rows, scores, "All sources" if fresh else "Development")
    if fresh:
        full_round(rows, scores, folder)
        check.report(*transfer(rows, scores), "Mixed transfer")
        for section in sorted({r["section"] for r in rows}):
            ix = [i for i, row in enumerate(rows) if row["section"] == section]
            check.report([rows[i] for i in ix],
                         {k: [v[i] for i in ix] for k, v in scores.items()}, section)
        return
    if audit.read("assistance-contexts-results")["current"] != scores["before"]:
        raise ValueError("Second-pass evidence changed")
    for make in (check.bench.access_cases.cases, check.passenger_cases.cases):
        sample, results = check.synthetic(make, VERSIONS)
        check.compare(sample, results)
        if results["current"] != results["before"]:
            raise ValueError("Changed prior controlled reading")
    if folder:
        first = check.replay(check.fresh(), folder, "passenger29.json", VERSIONS)
        if first["before"] != first["current"]:
            raise ValueError("Prior passenger results changed")
    if history:
        count, samples = check.archived(history, ("windows29.json", "revision29.json",
                                                  "qualification29.json", "access29.json"))
        weights = reader.load()
        added = 0
        for text in samples:
            previous, current = [f(text, weights) for _, f in VERSIONS]
            old, new = previous.pop("affected"), current.pop("affected")
            if previous != current or not all(item in new for item in old):
                raise ValueError("Review archive differences")
            added += len(new) - len(old)
        print(count, "files", len(samples), "distinct earlier texts", added, "added closure warnings")
    for version, data in check.boston(VERSIONS).items():
        print("Boston", version, data["correct"], "correct", data["warnings"], "warnings")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--history", type=Path)
    cli.add_argument("--fresh", action="store_true")
    args = cli.parse_args()
    run(args.fresh, args.captures, args.history)
