"""Verify both requested-fact studies and earlier editor choices offline."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from answer_roles import review
from citation_search import rank
from tools import answer_eval as final, request_eval as first, review_question as editor
from tools import citation_audit, semantic_practice, shift_audit

require = final.require


def trials():
    for path, digest in {
        "data/answer-scores.json": "b1ce99a39c3f4d2e7c64e8a4546e9fadb9db1272bce4ce315ba48ea949319fd3",
        "tools/answer_eval.py": "8567d604dafbae344019952a79e57474aaabbab31a397e993831e34f804bfa6a",
    }.items():
        require(final.panel.digest((ROOT / path).read_text(encoding="utf-8")) == digest, "Changed record "+path)
    final.locked()
    early = json.loads(first.RECORD.read_bytes())
    later = json.loads(final.RECORD.read_bytes())
    _, initial, _ = first.grade(early)
    groups, last, issues = final.grade(later)
    _, second, _ = final.grade(later, baseline=1)
    require(initial["hits"] == 67 and initial["false"] == 13 and initial["lost"] == 0, "First result changed")
    require(last == second and last["hits"] == 48 and last["false"] == 10 and last["lost"] == 0
            and last["gained"] == 1 and last["added_false"] == 0, "Follow-up changed")
    require(groups["focused"]["n"] == 21 and groups["focused"]["hits"] == 15
            and groups["focused"]["false"] == 4, "Topic subset changed")
    require(issues["hannon-19"] == ["gained"], "Missing gained challenge")
    return initial, last


def every_side():
    # Sensitivity check only. Count every determinate side, even in a DD or II pair.
    key = json.loads(final.KEY.read_bytes())["pairs"]
    rows = json.loads(final.RECORD.read_bytes())
    counts = Counter()
    for site, labels in key.items():
        for code, row in zip(labels, rows[site], strict=True):
            for label, (old, interim, new) in zip(code, row["challenge"], strict=True):
                counts[label] += 1
                counts["before_"+label] += int(old)
                counts["after_"+label] += int(new)
                if label == "I":
                    require(not (old or interim) or new, "Lost known warning")
                if label == "D":
                    require(not new or (old and interim), "Added false alert")
    return counts


def retained(q, lines, chosen, scores):
    result = review(q, lines, chosen, scores)
    prior = result.scoped
    require(result.visible[:len(prior.visible)] == prior.visible and set(result.visible) <= lines.keys()
            and len(result.visible) == len(set(result.visible)), "Changed, missing or duplicated evidence")
    require(result.compare is None or result.compare in result.visible, "Invisible suggestion")
    require(result.checks.action == prior.original.action and result.compare == prior.compare
            and result.checks.missing == prior.original.missing, "Practice prompts changed")
    return result


def practice():
    saved = semantic_practice.Recorded()
    pools, questions, hits, labels, _ = citation_audit.material()
    shift, newer = shift_audit.locked()
    panels = [(pools, questions, hits, labels),
              (shift["pools"], shift["questions"], json.loads(shift_audit.RESULT.read_bytes())["collect"], newer)]
    counts = Counter()
    for bank, queries, results, keys in panels:
        for qid, row in queries.items():
            docs = bank[row["station"]][0]
            text = {k: v["text"] for k, v in docs.items()}
            query = row["query"]
            scores = saved.scores(query, text)
            order = rank(results[qid], docs)
            for ids in (order.first_read, order.meaning[:2]):
                retained(query, text, ids, scores)
                counts["initial_views"] += 1
            counts["queries"] += 1
            for line in text:
                advice = retained(query, text, [line], scores)
                counts["choices"] += 1
                if advice.compare is not None:
                    counts["relevant" if advice.compare in keys[qid] else "unrelated"] += 1
    require(counts == dict(queries=145, initial_views=290, choices=1704, relevant=263, unrelated=3), "Practice differs")
    return counts


def earlier_examples(folder):
    from tools import condition_eval as ev, condition_retest as rt, semantic_eval as se, semantic_panel as sp
    previous = se.locked()
    labels = json.loads(se.LABELS.read_bytes())["pairs"]
    scores = json.loads(se.RESULT.read_bytes())
    for site, batch in sp.loaded(folder).items():
        for i, (q, a) in enumerate(batch):
            j = previous[site]["rows"][i]["competitor"]
            yield "previous", q, [a, batch[j][1]], [scores[site][i][i], scores[site][i][j]], labels[site][i]
    pages, fiction = ev.locked()
    for groups, record, labels in (
        (ev.inputs(pages, fiction, folder, True), ev.RECORD, ev.keys(fiction)),
        (rt.questions(folder), rt.RECORD, json.loads(rt.KEY.read_bytes())["pairs"]),
        (first.questions(folder), first.RECORD, json.loads(first.KEY.read_bytes())["pairs"]),
    ):
        scores = json.loads(record.read_bytes())
        for site, batch in groups.items():
            name = "fiction" if site in ev.CATEGORIES else "reused" if site in first.SITES else "previous"
            for i, (q, lines) in enumerate(batch):
                yield name, q, lines, scores[site][i]["scores"], labels[site][i]


def development(folder):
    from answer_roles import challenge
    counts = {name: Counter() for name in ("previous", "fiction", "reused")}
    for label, q, (a, b), (x, y), code in earlier_examples(folder):
        if code in ("DI", "ID"):
            counts[label].update(first.outcome(code, (challenge(q, a, b, x, y), challenge(q, b, a, y, x))))
    for name, expected in (("previous", (144, 73, 11, 79, 7)), ("fiction", (48, 40, 1, 40, 1)),
                           ("reused", (95, 67, 13, 78, 1))):
        c = counts[name]
        require(tuple(c[k] for k in ("n", "old_hits", "old_false", "hits", "false")) == expected
                and not c["lost"] and not c["added_false"], "Development differs")
    return counts


def diagnose(folder):
    # Descriptive decomposition after scoring. Never select a threshold or filter the primary test with this.
    data = json.loads(final.RECORD.read_bytes())
    key = json.loads(final.KEY.read_bytes())["pairs"]
    details, counts, opened = {}, Counter(), []
    for site, batch in final.questions(folder).items():
        for i, (q, passages) in enumerate(batch):
            code = key[site][i]
            if code not in ("DI", "ID"):
                continue
            name = f"{site}-{i+1}"
            row = data[site][i]
            for side, label in enumerate(code):
                r = review(q, dict(enumerate(passages)), [side], dict(enumerate(row["scores"])))
                require(r.paired == row["challenge"][side][-1], "Different decision with numeric IDs")
                if r.visible != r.scoped.visible:
                    opened.append((name, label))
                if not r.paired:
                    continue
                prompts = r.checks.missing + r.checks.outside
                if label == "D":
                    details[name] = prompts
                why = "+".join(k for k, flag in (("detail", prompts), ("condition", r.scoped.prompts),
                                                  ("comparison", r.compare is not None)) if flag)
                counts[("useful " if label == "I" else "false ") + (why or "prior")] += 1
    require(counts == {"useful comparison": 32, "useful detail+comparison": 3,
                       "useful detail": 13, "false detail": 10}, "Different prompt sources")
    require(opened == [("hannon-19", "I")], "Different evidence opened")
    return dict(counts), details


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, help="Also replay development cases and diagnose from original local HTML")
    args = parser.parse_args()
    initial, last = trials()
    print("Initial", first.rates(initial))
    print("Follow-up", first.rates(last))
    print("All sides", dict(every_side()))
    print("Practice", dict(practice()))
    demo = editor.locked("role-demo", editor.DEMO)
    for kind, (query, selected) in demo["questions"].items():
        result = editor.decision(query, demo["lines"], [selected], demo["scores"][kind], intent=True)
        require(result["requested"] == (kind,) and result["manual_review_required"]
                and not result["missing"] and result["compare"] is None, "Changed bike example")
    if args.local:
        for label, counts in development(args.local).items():
            print("Development", label, first.rates(counts))
        counts, details = diagnose(args.local)
        print("Follow-up prompt types", counts)
        print("False prompt triggers", details)


if __name__ == "__main__":
    main()
