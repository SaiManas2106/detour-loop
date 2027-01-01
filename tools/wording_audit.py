"""Audit the advisory on archived development questions, saved practice selections and held-out records."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import wording_eval as study
from tools.wording_panel import earlier, require
from tools.request_eval import outcome, rates
import booking_review
import response_review


def cases(records):
    extra = {q: (texts, raw, code) for tag, q, texts, raw, code in records if tag == "three"}
    for tag, q, texts, raw, code in records:
        if tag == "three":
            continue
        yield tag, q, texts, raw, code
        if q in extra and tag != "fiction":
            ts, rs, cs = extra[q]
            yield "rivals", q, texts[1:]+ts, raw[1:]+rs, code[1:]+cs
            yield "three", q, texts+ts, raw+rs, code+cs


def development(folder):
    _, _, records = earlier(folder)
    total, groups = Counter(), {k: Counter() for k in ("development", "fiction")}
    changes, distinct = Counter(), set()
    for tag, q, texts, raw, code in cases(records):
        lines, scores = dict(enumerate(texts)), dict(enumerate(raw))
        pairs = []
        total[tag] += 1
        for i, label in enumerate(code):
            before, evidence, after = study.decision(q, lines, i, scores)
            pairs.append((before, after))
            if evidence:
                require(label == "D", "Incorrect historical evidence label")
            if before != after:
                require(tag != "fiction" and label == ("I" if after else "D"),
                        "Unwanted development change")
                changes[tag, "caught" if after else "avoided"] += 1
                distinct.add((q, texts[i]))
        if tag in groups:
            if code in ("DI", "ID"):
                groups[tag].update(outcome(code, pairs))
            else:
                groups[tag]["excluded"] += 1
    print("Historical counts", total, "changes", changes, "distinct", len(distinct))
    for k, v in groups.items():
        print(k, rates(v))
    require(total == dict(development=1136, fiction=48, rivals=549, three=549), "Historical sample changed")


def practice():
    from citation_search import rank
    from tools import citation_audit, semantic_practice, shift_audit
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
                before = booking_review.review(query, text, ids, scores)
                after = response_review.expand(before, query, text, scores)
                require(before == after,
                        "Changed practice evidence at "+qid)
                checks += 1
    require(checks == 1994, "Changed practice coverage")
    print("Earlier practice selections preserved", checks)


PINS = {
    "tools/wording_eval.py": "7268e385fa0222ece8c17acbf4b1cf3b1fff31a38f282e6c9dd525fce36556da",
    "data/wording-scores.json": "f60ca9a7f94b871ad92920321a68cbfca8187fed252e2a6f84dcfdf61898790b",
}


def published():
    study.main.pinned(PINS)
    pages, key = study.locked()
    rows = json.loads(study.RECORD.read_bytes())
    groups, sides, changes, _, indirect = study.grade(rows, pages, key)
    c = groups["all"]
    require(study.release(groups, sides, indirect) and not study.target(c), "Release decision changed")
    require((c["n"], c["old_hits"], c["hits"], c["false"], c["excluded"]) == (100, 56, 57, 12, 16),
            "Primary count changed")
    print("All unfamiliar pairs", rates(c))
    for label, counts in study.subsets(rows, key).items():
        print(label, rates(counts))
    for context, counts in sides.items():
        require(counts["new_D"] == counts["old_D"] and counts["new_I"] == counts["old_I"]+counts["gained"],
                "Response rule unexpectedly suppressed a warning")
        print(context, "useful warnings before and after", counts["old_I"], counts["new_I"], "of", counts["I"])
    unique = set()
    for site, i, name, j, event in changes:
        require(event == "gained" and i in key["conditions"][site], "Expected new condition gaps only")
        unique.add((site, i, j))
    print("Distinct newly caught selections", sorted(unique))
    counts, matches = study.matches(rows, key)
    require(len(unique) == 4 and indirect["three"] == dict(n=6, old_false=1, false=1)
            and matches["indirect"] == matches["I"] == 0 and matches["D"] == 8 and matches["U"] == 1,
            "Attributions or changes drifted")
    print("Attributions by label", dict(matches), "out of", dict(counts))
    unchanged = [site for site in study.SITES if (c-groups[site])["gained"] == 0]
    require(unchanged == ["fare"], "Source sensitivity changed")
    print("Omitting this site removes the primary gain", unchanged[0])
    print("At current recall, 95% precision would allow", c["hits"]//19, "false prompts.")
    return pages, key, rows


def replay(folder, pages, key, rows):
    from tools import review_question as editor, try_response
    checks = Counter()
    for site, batch in study.select(pages, folder).items():
        for i, (q, passages) in enumerate(batch):
            record = rows[site][i]
            for name, ids in study.CONTEXTS.items():
                lines = {str(j): passages[j] for j in ids}
                scores = {str(j): record["scores"][j] for j in ids}
                for j, flags in zip(ids, record[name], strict=True):
                    ids_selected = [str(j)]
                    trial = try_response.compare(q, lines, ids_selected, scores)
                    release = editor.intent_view(q, lines, ids_selected, scores, coverage=True)[0]
                    require(trial["booking_warning"] == flags[0] and trial["response_warning"] == flags[2]
                            and bool(trial["finding"] and not flags[2]) == flags[1], "Comparison drift")
                    require(release.paired == (flags[0] or flags[2]) and release.visible == trial["visible"]
                            and release.scoped.original.selected == tuple(ids_selected), "Coverage changed")
                    checks[name] += 1
    print("Replay by setting", dict(checks))
    require(checks == dict(pair=232, rivals=232, three=348), "Incomplete replay")


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, help="Recompute historical overlap and check the editor on archived text")
    args = parser.parse_args()
    pages, key, rows = published()
    practice()
    if args.local:
        replay(args.local, pages, key, rows)
        development(args.local)
    print("Optional condition checks preserved every earlier warning on this sample.")


if __name__ == "__main__":
    run()
