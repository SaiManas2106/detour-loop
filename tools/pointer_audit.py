"""Verify the frozen records offline and compare the individual scorers without changing the rule."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import pointer_eval as study
from tools.wording_panel import require
from tools import try_pointer as trial

PINS = {
    "data/pointer-warnings.json": "4664ec029c481f4069cf46fb05c8825aceb2a1363ad1917f9ae933c32c9eb8b9",
    "data/pointer-scores.json": "f1676ede6b9079ba32391d2f1982dffd9eb8c335139238d74aacae9d200991ed",
    "tools/pointer_eval.py": "db0708be7cf0ac1cd8afe8ea5a946d03c8159ade16828932c7524f2ebaf977d9",
}


def ranks(values, key, context):
    """Post-study diagnostic. A forced choice does not assess whether an answer exists."""
    counts = Counter()
    for site, batch in values.items():
        for i, row in enumerate(batch):
            labels = key["triples"][site][i]
            _, picked, votes = row[context]
            scores = [(*s, m) for s, m in zip(row["scores"], row["margins"], strict=True)]
            expected = []
            for axis, name in enumerate(("question", "relevance", "answer span")):
                order = sorted(study.CONTEXTS[context], key=lambda j: scores[j][axis], reverse=True)
                j, k = order[:2]
                if scores[j][axis] == scores[k][axis]:
                    counts[name, "tie"] += 1
                    continue
                counts[name, labels[j]] += 1
                if picked is not None:
                    counts["offered "+name, labels[j]] += 1
                    if picked == j:
                        expected.append(name)
            require(expected == votes, "Votes do not match the recorded scores")
            if len(votes) == 3:
                counts["unanimous", labels[picked]] += 1
    return counts


def warning_check(folder, pages, values):
    """Secondary replication only. Compare both released options on the same later sample."""
    from tools import review_question as editor
    from tools.wording_eval import CONTEXTS
    rows = {}
    for site, batch in pages["panel"].items():
        rows[site] = []
        for i, (q, passages) in enumerate(study.restore(site, batch, folder)):
            record = values[site][i]
            row = {}
            for mode, positions in CONTEXTS.items():
                lines = {str(j): passages[j] for j in positions}
                scores = {str(j): record["scores"][j] for j in positions}
                flags = []
                for j in positions:
                    inputs = q, lines, [str(j)], scores
                    before = editor.intent_view(*inputs, booking=True)[0]
                    after = editor.intent_view(*inputs, coverage=True)[0]
                    require(before.visible == after.visible and before.scoped == after.scoped
                            and (after.paired or not before.paired), "Changed selection or lost warning")
                    flags.append([before.paired, after.paired])
                row[mode] = flags
            rows[site].append(row)
    return rows


def recount(rows, key):
    from tools.wording_eval import CONTEXTS
    counts = {name: Counter() for name in ("clear", "conditional", "indirect", *CONTEXTS)}
    require(rows.keys() == key["triples"].keys(), "Missing results")
    for site, batch in rows.items():
        for i, (row, labels) in enumerate(zip(batch, key["triples"][site], strict=True), 1):
            for mode, positions in CONTEXTS.items():
                for j, (old, new) in zip(positions, row[mode], strict=True):
                    require(type(old) is bool and type(new) is bool and (new or not old), "Lost warning")
                    groups = [mode]
                    if mode == "pair" and set(labels[:2]) == {"D", "I"}:
                        groups.append("clear")
                        if i in key["conditions"][site]:
                            groups.append("conditional")
                    if mode == "three" and [i, j+1] in key["indirect"][site]:
                        groups.append("indirect")
                    if new != old:
                        require((site, i, labels[j]) == ("queens", 7, "I"), "Unexpected secondary change")
                    for group in groups:
                        label = labels[j]
                        counts[group].update({label: 1, "old"+label: int(old), "new"+label: int(new)})
    return counts

def historical(folder, models):
    """Replay only the six prior indirect cases as diagnostics, outside the new panel."""
    from answerability import Reader
    past = study.previous
    pages, key = past.locked()
    saved = json.loads(past.RECORD.read_bytes())
    reader = Reader(models)
    results = Counter()
    for site, marks in key["indirect"].items():
        if not marks:
            continue
        rows = past.restore(site, pages["panel"][site], folder)
        for i, j in marks:
            q, texts = rows[i-1]
            scores = dict(enumerate(saved[site][i-1]["scores"]))
            spans = {a: reader(q, text) for a, text in enumerate(texts)}
            _, pos, _ = study.scenario(q, texts, scores, spans, (0, 1, 2))
            label = "abstain" if pos is None else key["triples"][site][i-1][pos]
            results[label] += 1
            results["identified"] += int(pos == j-1)
            print("Earlier", site, i, label)
    print("Earlier cases, diagnostic only", dict(results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    check = parser.add_mutually_exclusive_group()
    check.add_argument("--local", type=Path, help="Recompute the secondary warning check from the six saved sites")
    check.add_argument("--online", action="store_true", help="Recompute secondary warnings from the public FAQs")
    parser.add_argument("--historical", type=Path, help="Local snapshots of the earlier study")
    parser.add_argument("--models", type=Path, help="Existing local answer reader for the earlier study")
    args = parser.parse_args()
    require(bool(args.historical) == bool(args.models), "Specify both historical snapshots and local reader")
    study.main.pinned(PINS)
    pages, key = study.locked()
    values = json.loads(study.RECORD.read_bytes())
    results = study.grade(values, pages, key)
    both = study.grade(values, pages, key, True)
    for context, expected in (("three", (50, 40, 40, 0, 0, 2, 2, 50, 40, 0, 0, 1)),
                              ("rivals", (50, 14, 3, 11, 0, 0, 0, 3, 3, 46, 11, 0))):
        original, pointer, union = (results[context][m] for m in ("response", "pointer", "union"))
        fields = "questions offered D I U indirect identified answerable covered neither unsupported overlap".split()
        require(tuple(pointer[k] for k in fields) == expected, "Pointer result changed")
        require(union == pointer and original["offered"] == original["D"] == pointer["overlap"],
                "Unexpected change to evidence coverage")
        r = both[context]["pointer"]
        require((r["questions"], r["D"], r["I"], r["U"]) ==
                ((35, 28, 0, 0) if context == "three" else (35, 2, 6, 0)), "Condition result changed")
        counts = ranks(values, key, context)
        totals = [counts[model, "D"] for model in ("question", "relevance", "answer span")]
        require(totals == ([33, 48, 45] if context == "three" else [3, 3, 3]), "Ranking result changed")
        require(counts["unanimous", "I"] == (0 if context == "three" else 3), "Unanimity count changed")
        print(context, "sufficient first choices of question, relevance and answer reader models", totals)
    for case in trial.CASES:
        inputs = trial.example(case)
        review = trial.editor.decision(*inputs, coverage=True)
        result = trial.inspect(*inputs, trial.recorded(case))
        require(result["review"] == review and result["status"] in ("inspect", "abstain"), "Review changed")
    warnings = json.loads((ROOT / "data/pointer-warnings.json").read_bytes())
    totals = recount(warnings, key)
    expected = {
        "clear": (49, 27, 28, 49), "conditional": (34, 19, 20, 34),
        "indirect": (0, 0, 0, 2), "pair": (49, 27, 28, 51),
        "rivals": (96, 9, 11, 3), "three": (96, 53, 55, 53),
    }
    for name, result in totals.items():
        fields = "I oldI newI D oldD newD U oldU newU".split()
        require(tuple(result[k] for k in fields) == (*expected[name], 0, 0, int(name in ("rivals", "three")), 0, 0),
                "Unexpected secondary warning count")
    if args.local or args.online:
        require(warning_check(args.local, pages, values) == warnings, "Secondary warnings changed")
    print("Secondary warning check only. Clear pairs 27 -> 28 useful of 49, zero false in either version.")
    if args.historical:
        historical(args.historical, args.models)
    print("50 questions checked. All 40 suggestions with published answers were sufficient. "
          "Withheld answers left 11 unsupported suggestions on 46 empty cases. Warnings preserved.")


if __name__ == "__main__":
    main()
