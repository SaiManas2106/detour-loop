"""Audit benefit and booking checks. No external services or raw FAQ copies required by default."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import answer_eval, discount_eval, fare_eval, fare_recheck, request_audit, request_eval
from tools import review_question as editor, citation_audit, semantic_practice, shift_audit
from citation_search import rank
from fare_guard import review

require = fare_eval.require
PINS = {
    "data/fare-scores.json": "e9b7439fde1d3c00c1f7c1797be2f761f50b7f34670dc07ddd811bf65a7055a5",
    "data/discount-scores.json": "abab62bae121dc4668c23477a27fffb5f8e2b8f04b03a36c901903b4fd034151",
    "data/fare-recheck-scores.json": "8ce4add68c76ea87d05e5e88f243415794078ed104b9d38c13e85c4826c6dba0",
    "tools/fare_recheck.py": "811162c8e6b79056554672fbc2a19717edc319924f015566ce8e8ce3e2d1f536",
}
METRICS = ("n", "old_hits", "old_false", "hits", "false", "lost", "gained", "added_false", "avoided_false")


def trials():
    fare_eval.pinned(PINS)
    for name, trial, expected in (
        ("Initial", fare_eval, (51, 23, 4, 24, 5, 1, 2, 2, 1)),
        ("Concessions", discount_eval, (20, 10, 4, 12, 2, 0, 2, 0, 2)),
        ("Fresh", fare_recheck, (53, 31, 22, 31, 17, 1, 1, 1, 6)),
    ):
        result = json.loads(trial.RECORD.read_bytes())
        key = json.loads(trial.KEY.read_bytes())
        groups, sides, issues = fare_eval.grade(result, trial.locked(), key)
        focus = groups["focus"]
        require(tuple(focus[k] for k in METRICS) == expected, "Changed decision counts in "+name)
        print(name, request_eval.rates(focus))
        if name == "Fresh":
            for k in ("control", "all", *fare_eval.TOPICS.values()):
                print(k, request_eval.rates(groups[k]))
            for site in trial.SITES:
                without = focus - groups[site+"/focus"]
                print("Screen omitting", site, request_eval.rates(without))
            print("Every proposed answer", dict(sides))
            print("Changed decisions", {k: v for k, v in issues.items() if set(v)-{"false", "miss"}})


def practice():
    saved = semantic_practice.Recorded()
    pools, questions, hits, _, _ = citation_audit.material()
    shift, _ = shift_audit.locked()
    counts = Counter()
    for bank, queries, results in (
        (pools, questions, hits),
        (shift["pools"], shift["questions"], json.loads(shift_audit.RESULT.read_bytes())["collect"])
    ):
        for qid, row in queries.items():
            docs = bank[row["station"]][0]
            text = {k: v["text"] for k, v in docs.items()}
            query = row["query"]
            scores = saved.scores(query, text)
            order = rank(results[qid], docs)
            counts["queries"] += 1
            for ids in (order.first_read, order.meaning[:2], *([k] for k in text)):
                before = request_audit.retained(query, text, ids, scores)
                after = review(query, text, ids, scores)
                require(before.visible == after.visible and before.checks == after.checks
                        and before.compare == after.compare and before.paired == after.paired,
                        "Changed practice decision for "+qid)
                counts["selections"] += 1
    require(counts == {"queries": 145, "selections": 1994}, "Changed practice coverage")
    return counts


def development(folder):
    data = json.loads(answer_eval.RECORD.read_bytes())
    key = json.loads(answer_eval.KEY.read_bytes())["pairs"]

    def examples():
        yield from request_audit.earlier_examples(folder)
        for k, batch in answer_eval.questions(folder).items():
            for i, (q, lines) in enumerate(batch):
                yield "earlier", q, lines, data[k][i]["scores"], key[k][i]

    public, fictional = Counter(), Counter()
    for label, q, lines, scores, code in examples():
        counts = fictional if label == "fiction" else public
        if code not in ("ID", "DI"):
            counts["excluded"] += 1
            continue
        row = fare_recheck.calculate({"x": [(q, lines)]}, saved={"x": [{"scores": scores}]})["x"][0]
        counts.update(request_eval.outcome(code, row["challenge"]))
    for trial in (fare_eval, discount_eval):
        manifest, inputs = trial.select(folder)
        require(manifest == trial.locked(), "Local source changed")
        rows = fare_recheck.calculate(inputs, saved=json.loads(trial.RECORD.read_bytes()))
        groups, _, _ = fare_eval.grade(rows, manifest, json.loads(trial.KEY.read_bytes()))
        public.update(groups["all"])
    require(tuple(public[k] for k in METRICS) == (415, 248, 28, 251, 19, 0, 3, 0, 9), "Changed development")
    print("Previously seen public pairs", request_eval.rates(public))
    print("Constructed pairs", request_eval.rates(fictional))


def diagnose(folder):
    """Trace the release decision on every side, with the original prompt preserved by the CLI."""
    trial = fare_recheck
    manifest, inputs = trial.select(folder)
    require(manifest == trial.locked(), "Recheck question drift")
    key = json.loads(trial.KEY.read_bytes())["pairs"]
    log = json.loads(trial.RECORD.read_bytes())
    reasons = Counter()
    for site, batch in inputs.items():
        for i, (q, pair) in enumerate(batch):
            record = log[site][i]
            code = key[site][i]
            for j, label in enumerate(code):
                args = q, dict(enumerate(pair)), [j], dict(enumerate(record["scores"]))
                view = editor.decision(*args, fares=True)
                proposed = view.pop("fare_trial")
                require(view == editor.decision(*args, intent=True), "Changed the editor")
                require([proposed["prior_prompt"], proposed["proposed_prompt"]] == record["challenge"][j],
                        "Trial replay changed")
                if (code not in ("ID", "DI") or not proposed["proposed_prompt"]
                        or manifest["panel"][site]["rows"][i]["group"] != "focus"):
                    continue
                signals = (("details", proposed["missing"] or proposed["outside"]),
                           ("comparison", proposed["compare"] is not None),
                           ("conditions", proposed["check_conditions"]))
                reasons[label, "+".join(k for k, flag in signals if flag) or "prior"] += 1
    require(reasons == {("I", "details"): 19, ("D", "details"): 13, ("I", "comparison"): 12,
                        ("D", "comparison"): 4}, "Different warning sources")
    print("Screened warnings by source", dict(reasons))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, help="Also replay development on local archives")
    args = parser.parse_args()
    trials()
    demo = editor.locked("fare-demo", editor.FARE_DEMO)
    for k, (query, selected) in demo["questions"].items():
        advice, visible, _ = editor.intent_view(query, demo["lines"], [selected], demo["scores"][k], fares=True)
        require(visible.original.selected == (selected,) and advice.paired == (k == "amount"),
                "Different prompt in "+k)
    print("Practice", dict(practice()))
    if args.local:
        development(args.local)
        diagnose(args.local)


if __name__ == "__main__":
    main()
