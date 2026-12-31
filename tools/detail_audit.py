"""Audit the editor's decision to retire a prompt. Offline unless local copies are supplied for replay."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from citation_search import rank
from detail_review import review
from tools import answer_eval, citation_audit, detail_eval as study, discount_eval, fare_eval, fare_recheck
from tools import request_audit, request_eval, review_question as editor, semantic_practice, shift_audit
from tools.condition_eval import target

require = study.require
PINS = {
    "tools/detail_eval.py": "160a813295a03e83402d040c6e4a8f7afda9b2e3b405d62ba07dcc103005d6fb",
    "data/detail-scores.json": "37fd950c472f8abf1602a6bfacd2ba0f77d8de020f02f50f29f605f7d125c3ec",
}


def trial():
    fare_eval.pinned(PINS)
    pages, key = study.locked()
    rows = json.loads(study.RECORD.read_bytes())
    groups, sides, changes, _ = study.grade(rows, pages, key)
    primary = groups["focus"]
    rank_groups, control, _, _ = study.grade(rows, pages, key, method=1)
    require(study.release(groups, sides) and not target(primary), "Release and target must remain separate")
    require((primary["n"], primary["old_hits"], primary["hits"], primary["old_false"],
             primary["false"], primary["lost"]) == (55, 33, 33, 9, 8, 0), "Different primary result")
    require(sides["neither"]["I"] == 162 and sides["neither"]["new_I"] == 51
            and control["neither"]["new_I"] == 50 and not study.release(rank_groups, control),
            "Missing-answer comparison differs")
    require(changes == [("sea", 8, "pair", 1, "avoided"), ("sea", 8, "three", 1, "avoided")],
            "Unexpected changes")
    print("New screen", request_eval.rates(primary))
    print("All pairs", request_eval.rates(groups["all"]))
    print("Without the one improved operator", request_eval.rates(primary-groups["sea/focus"]))
    print("No supporting answer", dict(sides["neither"]))
    print("Ranking only", dict(control["neither"]))


def practice():
    saved = semantic_practice.Recorded()
    pools, questions, hits, _, _ = citation_audit.material()
    shift, _ = shift_audit.locked()
    checks = 0
    for bank, queries, results in (
        (pools, questions, hits),
        (shift["pools"], shift["questions"], json.loads(shift_audit.RESULT.read_bytes())["collect"]),
    ):
        for qid, row in queries.items():
            docs = bank[row["station"]][0]
            text = {k: v["text"] for k, v in docs.items()}
            query = row["query"]
            scores = saved.scores(query, text)
            order = rank(results[qid], docs)
            for ids in (order.first_read, order.meaning[:2], *([k] for k in text)):
                before = request_audit.retained(query, text, ids, scores)
                after = review(query, text, ids, scores)
                require(before == after, "Changed practice evidence at "+qid)
                checks += 1
    require(checks == 1994, "Changed practice coverage")
    print("Earlier practice selections preserved", checks)


def earlier(folder):
    yield from request_audit.earlier_examples(folder)
    for trial in (answer_eval, fare_eval, discount_eval, fare_recheck):
        if trial is answer_eval:
            batch = trial.questions(folder)
        else:
            manifest, batch = trial.select(folder)
            require(manifest == trial.locked(), "Earlier page changed")
        labels = json.loads(trial.KEY.read_bytes())["pairs"]
        data = json.loads(trial.RECORD.read_bytes())
        for site, pairs in batch.items():
            for n, (q, lines) in enumerate(pairs):
                yield "public", q, lines, data[site][n]["scores"], labels[site][n]


def development(folder):
    public, fictional = Counter(), Counter()
    changes = Counter()
    for tag, q, passages, scores, code in earlier(folder):
        decisions = []
        for j, label in enumerate(code):
            before, _, after = study.decision(q, dict(enumerate(passages)), j, dict(enumerate(scores)))
            if before != after:
                changes[label] += 1
            decisions.append((before, after))
        total = fictional if tag == "fiction" else public
        if code in ("DI", "ID"):
            total.update(request_eval.outcome(code, decisions))
        else:
            total["excluded"] += 1
    require(changes == {"D": 15} and public["lost"] == public["added_false"] == 0
            and (public["n"], public["hits"], public["old_false"], public["false"]) == (488, 286, 51, 36),
            "Earlier prompt changes differ")
    print("Development", request_eval.rates(public))
    print("Fiction", request_eval.rates(fictional))


def replay_editor(folder):
    """Check all settings using the same presentation path as the local desk."""
    pages, _ = study.locked()
    manifest, inputs = study.select(folder)
    require(pages == manifest, "Page drift")
    rows = json.loads(study.RECORD.read_bytes())
    count = 0
    for site, pairs in inputs.items():
        for i, (q, passages) in enumerate(pairs):
            record = rows[site][i]
            for name, ids in study.CONTEXTS.items():
                lines = {str(j): passages[j] for j in ids}
                scores = {str(j): record["scores"][j] for j in ids}
                for j, flags in zip(ids, record[name], strict=True):
                    result, visible, _ = editor.intent_view(q, lines, [str(j)], scores)
                    require(result.paired == flags[2] and visible.original.selected == (str(j),),
                            "Editor differs at "+site)
                    count += 1
    require(count == 658, "Unexpected replay coverage")
    print("Editor decisions reproduced", count)


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, help="Also replay archived development and full editor decisions")
    args = parser.parse_args()
    trial()
    demo = editor.locked("detail-demo", editor.DETAIL_DEMO)
    for case, (q, k) in demo["questions"].items():
        outcome = editor.decision(q, demo["lines"], [k], demo["scores"][case], intent=True)
        require(outcome["manual_review_required"] and outcome["selected"] == (k,)
                and bool(outcome["missing"]) == (case in ("price", "payment")), "Example drift at "+case)
    practice()
    if args.local:
        development(args.local)
        replay_editor(args.local)


if __name__ == "__main__":
    run()
