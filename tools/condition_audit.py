"""Reproduce the two pinned trials and check every earlier editor selection without network access."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from citation_search import rank
from condition_review import review
from semantic_review import evaluate
from tools import citation_audit, condition_eval as first, condition_retest as second, review_question as rq
from tools import semantic_practice as practice, shift_audit

require = first.require
PINS = {
    "tools/condition_retest.py": "c479dfb02a940e2b882b0a277bff25d54811aa613e0499ba544fc3a5d4b6e5e7",
    "data/condition-scores.json": "a6f6f1100adba3adbd25c05eece75105baf2d712128f76da0b75063425fbd795",
    "data/condition-retest-scores.json": "473870af83670a01199d300c5591048fbde991fb1572cb3d94d2157ea1b7d4df",
}


def trials():
    for path, digest in PINS.items():
        require(first.panel.digest((ROOT / path).read_text(encoding="utf-8")) == digest, "Changed record "+path)
    pages, fiction = first.locked()
    data = json.loads(first.RECORD.read_bytes())
    groups = first.inputs(pages, fiction)
    first.verify(data, groups)
    # Ensure all 48 original fictional decisions still reproduce with the follow-up interpreter.
    replay = second.calculate(groups, stored=data)
    for k in groups:
        require(replay[k] == data[k], "Changed fictional decisions")
    stats, _ = first.grade(data, first.keys(fiction))
    second.locked()
    _, follow, _ = second.grade(json.loads(second.RECORD.read_bytes()))
    return dict(first_public=stats["public"], targeted=stats["fictional"], follow_up=follow)


def retain(query, lines, selected, scores):
    before = evaluate(query, lines, selected, scores)
    after = review(query, lines, before)
    require(after.original == before and after.visible[:len(before.visible)] == before.visible
            and len(set(after.visible)) == len(after.visible) and set(after.visible) <= lines.keys(),
            "Evidence disappeared, changed or repeated")
    require(after.compare is None or after.compare in after.visible, "Invisible suggestion")
    return before, after


def diagnostics():
    saved = practice.Recorded()
    pools, questions, hits, labels, _ = citation_audit.material()
    shift, newer = shift_audit.locked()
    panels = [(pools, questions, hits, labels),
              (shift["pools"], shift["questions"], json.loads(shift_audit.RESULT.read_bytes())["collect"], newer)]
    counts = Counter()
    for pools, questions, results, labels in panels:
        for qid, row in questions.items():
            docs = pools[row["station"]][0]
            text = {k: v["text"] for k, v in docs.items()}
            query = row["query"]
            scores = saved.scores(query, text)
            truth = set(labels[qid])
            order = rank(results[qid], docs)
            for name, ids in (("desk", order.first_read), ("meaning", order.meaning[:2])):
                old, new = retain(query, text, ids, scores)
                counts[name+"_before"] += int(bool(truth) and truth <= set(old.visible))
                counts[name+"_after"] += int(bool(truth) and truth <= set(new.visible))
                counts[name+"_holds"] += int(bool(new.original.missing))
            counts["questions"] += 1
            for line in text:
                old, new = retain(query, text, [line], scores)
                start = set(old.selected + old.expanded)
                state = "absent" if not truth else "complete" if truth <= start else "partial"
                counts[state] += 1
                counts[state+"_old_hint"] += int(old.compare is not None)
                counts[state+"_new_hint"] += int(new.compare is not None)
                counts[state+"_context"] += int(bool(new.contextual))
                counts[state+"_condition_warning"] += int(bool(new.prompts))
                counts[state+"_reconsider"] += int(old.action == "review" and (new.compare is not None or bool(new.prompts)))
                counts["earlier_useful"] += int(old.compare in truth)
                counts["useful"] += int(new.compare in truth)
                counts["lost_useful"] += int(old.compare in truth and new.compare != old.compare)
                counts["wrong_condition"] += int(any(k in truth for k in new.differences))
                if state == "partial":
                    counts["prior_full"] += int(truth <= set(old.visible))
                    counts["now_full"] += int(truth <= set(new.visible))
    require(counts["questions"] == 145 and sum(counts[k] for k in ("absent","complete","partial")) == 1704,
            "Missing earlier decisions")
    return counts


def stations():
    key = rq.locked("scenario-key", "2e7fad450256467f25082d4f825c8723451252a357903045b8036b7855e771cd")
    scores = rq.locked("scenario-scores", rq.SCORES)
    counts, decisions = Counter(), {}
    for case, (q, lines) in rq.examples().items():
        old, new = retain(q, lines, rq.lexical(q, lines)[:2], scores[case])
        needed = set(key[case])
        counts.update(before=int(bool(needed) and needed <= set(old.visible)),
                      after=int(bool(needed) and needed <= set(new.visible)),
                      before_lines=len(old.visible), after_lines=len(new.visible))
        decisions[case] = new
    return counts, decisions


if __name__ == "__main__":
    for name, counts in trials().items():
        print(name, dict(counts))
    print("Earlier 145", dict(diagnostics()))
    print("Earlier 18", dict(stations()[0]))
