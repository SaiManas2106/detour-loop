"""Verify the frozen missing-answer study without live models or network access."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import absence_eval as study, check_evidence as app
from tools.wording_panel import require
from passage_support import LOW, features, linear, WEIGHTS

PINS = {
    "data/absence-scores.json": "79d1aab6ff5b3fb5e91365cd852e921012fb3e391c4f61e85cca86670c9bed07",
    "tools/absence_eval.py": "186aaa8a67e5c711ebdfac8c929e980dc65c408edf3c2da46011a578aa26a91e",
}


def examples():
    for name in app.CASES:
        q, lines, chosen, scores, spans = app.example(name)
        removed = app.CASES[name]
        read = lambda question, current: {k: spans[k] for k in current}
        preview = app.minus_one(q, lines, chosen, scores, read, removed)
        require(preview["withdrawal"]["prior_suggestion"] == removed, "Example changed")
        require(preview["status"] == ("ask" if name == "assist" else "abstain"), "Example outcome changed")
        require(preview["review"]["selected"] == tuple(chosen) and not preview["suggestion"], "Selection drift")


def replay(folder, pages, records):
    batches = study.select(pages, folder)
    checks = Counter()
    for site, batch in batches.items():
        for (q, texts), row in zip(batch, records[site], strict=True):
            lines = dict(enumerate(texts))
            scores = dict(enumerate(row["scores"]))
            read = lambda question, current: {k: row["margins"][k] for k in current}
            preview = app.minus_one(q, lines, [1], scores, read, 0)
            change = preview["withdrawal"]
            require(change["comparison_available"] and change["prior_suggestion"] == row["three"][1],
                    "Cannot reproduce the prior comparison")
            require([preview["previous_suggestion"], preview["suggestion"], preview["status"], preview["basis"]]
                    == row["rivals"], "Preview changed")
            require(0 not in preview["review"]["visible"] and preview["review"]["selected"] == (1,),
                    "Selection or withdrawn source changed")
            for c, ids in study.CONTEXTS.items():
                current = {i: lines[i] for i in ids}
                raw = {i: scores[i] for i in ids}
                for j in ids:
                    expected = app.editor.decision(q, current, [j], raw, coverage=True)
                    result = app.check(q, current, [j], raw, read)
                    require(expected == result["review"] and result["manual_review_required"],
                            "Existing warning or selection changed")
                    require(result["suggestion"] == row[c][1] and result["status"] == row[c][2],
                            "Unexpected comparison")
                    checks[c] += 1
    require(checks == {"three": 336, "pair": 224, "rivals": 224}, "Incomplete editor replay")
    print("All 112 withdrawals and 784 prior editorial decisions preserved.")


def recount(records, pages, key):
    groups, warnings = study.grade(records, pages, key)
    require(warnings == {"n": 92, "I": 51, "D": 8}, "Earlier warning counts changed")
    fields = "answerable empty D I U lost gained unsupported ask correct".split()
    expected = {
        "three": (103, 3, 69, 3, 2, 1, 5, 1, 3, 1),
        "pair": (103, 3, 79, 2, 2, 1, 3, 1, 3, 1),
        "rivals": (16, 95, 9, 33, 0, 0, 0, 31, 19, 19),
        "stress": (119, 98, 88, 35, 2, 1, 3, 32, 22, 20),
    }
    for c, methods in groups.items():
        row = methods["candidate"]
        require(tuple(row[k] for k in fields) == expected[c], "Unexpected result for " + c)
        require(row["D"] - row["gained"] + row["lost"] == methods["vote"]["D"], "Baseline drift")
        for t in methods.values():
            require(t["n"] == t["D"]+t["I"]+t["U"]+t["ask"]+t["abstain"], "Missing decision")
            require(t["empty"] == t["unsupported"] + t["correct"] + t["quiet"], "Uncounted missing answer")
    require(study.decision(groups) == {"candidate": False, "ask_only": False}, "Unexpected release condition")
    changes = Counter()
    for site, batch in records.items():
        for i, row in enumerate(batch):
            values = [linear(features(s, m), WEIGHTS) for s, m in zip(row["scores"], row["margins"], strict=True)]
            for c, ids in study.CONTEXTS.items():
                require((max(values[j] for j in ids) <= -LOW) == (row[c][2] == "ask"), "Request drift")
            labels = key["triples"][site][i]
            old, new = row["rivals"][:2]
            if labels[1:] == "II" and (old is None) != (new is None):
                changes["introduced" if old is None else "prevented"] += 1
            if app.appeared_after_removal(row["three"][1], new):
                changes[labels[new]] += 1
    require(changes == {"introduced": 3, "prevented": 4, "D": 7, "I": 31}, "Unexpected withdrawal effects")
    print("Missing alternatives, 4 unsupported suggestions prevented and 3 introduced.")
    print("Post-study withdrawal diagnostic, 31 insufficient and 7 useful suggestions appeared only after removal.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, help="Optional offline archives for full interface replay")
    args = parser.parse_args()
    study.main.pinned(PINS)
    pages, key = study.locked()
    records = json.loads(study.RECORD.read_bytes())
    recount(records, pages, key)
    examples()
    if args.local:
        replay(args.local, pages, records)
    print("112 questions checked. Neither candidate passed. Original editor preserved.")


if __name__ == "__main__":
    main()
