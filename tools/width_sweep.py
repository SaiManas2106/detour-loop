"""Measure sensitivity across the remaining widths, using public examples only."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import sys
import textwrap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import reflow_study as study

WIDTHS = sorted(set(range(32, 101)) - {37, 58, 71, 94})
REPORT = study.DATA.with_name("widths.json")


def run():
    rows = json.loads((ROOT / "data" / "real-boston.json").read_bytes())
    weights = study.study.reader.load()

    @lru_cache(maxsize=2048)
    def predict(text):
        return sorted(set(study.VERSIONS[0](text, weights)["model"]))

    scores = []
    layouts = set()
    for width in WIDTHS:
        pairs = []
        changed, harm, recovered = 0, [], []
        for row in rows:
            text = row["header"]+"\n"+row["text"]
            fmt = "\n".join(textwrap.fill(line, width=width, break_long_words=False, break_on_hyphens=False)
                            for line in text.splitlines())
            layouts.add(fmt)
            changed += int(text != fmt)
            # Production has exactly one additional step before predict_document.
            before = predict(fmt)
            current = predict(study.lift_reflow.unwrap(fmt))
            truth = set(row["expected"])
            for left, right, dest in ((before, current, harm), (current, before, recovered)):
                dest.extend([row["id"], key] for key in sorted((set(left)-set(right)) & truth))
            pairs.append([[row["expected"], None], [before, None], [current, None]])
        s = study.study.statistics(pairs)["passenger"]
        scores.append(dict(width=width, changed=changed, **s, losses=harm, recoveries=recovered))
    return dict(unique_layouts=len(layouts), results=scores)


def report(data):
    rows = data["results"]
    if [r["width"] for r in rows] != WIDTHS:
        raise ValueError("Check width range")
    for r in rows:
        if (r["n"] != 196 or r["lost"] != len(r["losses"]) or r["gained"] != len(r["recoveries"])
                or r["current_correct"] - r["before_correct"] != r["gained"] - r["lost"]
                or any(r[k+"_correct"] + r[k+"_missed"] != 159 for k in ("before", "current"))):
            raise ValueError("Link counts changed")
    print("Widths", len(rows), "distinct inputs", data["unique_layouts"])
    for k in ("before", "current"):
        def precision(r):
            return r[k+"_correct"] / (r[k+"_correct"]+r[k+"_extra"])
        p = min(rows, key=precision)
        q = min(rows, key=lambda x:x[k+"_correct"])
        print(k, "precision >=95%", sum(precision(r)>=.95 for r in rows), "minimum", precision(p), p["width"],
              "minimum recall", q[k+"_correct"]/159, q["width"])
        print(k, "correct / extra / missed", [sum(r[k+"_"+f] for r in rows) for f in ("correct", "extra", "missed")])
    print("Widths meeting link-level rule", sum(study.audit.field.decision(r) == "meets sample target" for r in rows),
          "recall declined", sum(r["current_correct"] < r["before_correct"] for r in rows))
    for k in ("losses", "recoveries"):
        print(k, sum(len(r[k]) for r in rows), "unique links", len({tuple(x) for r in rows for x in r[k]}))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--rerun", action="store_true", help="Rerun all 12,740 paired layouts")
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    if args.rerun or args.record:
        result = run()
        if args.record:
            with REPORT.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(result, out, separators=(",", ":"))
                out.write("\n")
        if result != json.loads(REPORT.read_bytes()):
            raise ValueError("Width results changed")
    report(json.loads(REPORT.read_bytes()))
