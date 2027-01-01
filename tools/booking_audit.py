"""Audit the two successive, separately scored booking studies. No network or model download."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import booking_eval as first, implication_eval as second
from tools import fare_eval, review_question as editor, subject_eval as previous
from tools.booking_panel import require
from tools.condition_eval import target
from tools.request_eval import outcome, rates
import booking_review
import implication_review


def phrases(question):
    words = re.findall(r"\w+", question.casefold())
    return {tuple(words[i:i+4]) for i in range(len(words)-3)}


def overlap(batches, historical):
    """Classify every question before looking at outcomes. Exclude both sides of any in-batch repeat."""
    grams = {site: [phrases(q) for q, _ in batch] for site, batch in batches.items()}
    freq = Counter(g for entries in grams.values() for current in entries for g in current)

    def category(current):
        if not current:
            return "S"
        if current & historical:
            return "E"
        return "C" if any(freq[g] > 1 for g in current) else "N"

    return {site: "".join(map(category, entries)) for site, entries in grams.items()}


def split_counts(marks, key, rows):
    """Exploratory sensitivity check. Same clear pairs and decisions, without tuning any rule."""
    totals = {name: Counter(n=0, excluded=0) for name in ("shared", "remaining", "short")}
    require(marks.keys() == rows.keys(), "Overlap sources changed")
    for site, tags in marks.items():
        for tag, labels, record in zip(tags, key["triples"][site], rows[site], strict=True):
            require(tag in "SECN", "Invalid overlap group")
            counts = totals["shared" if tag in "EC" else "remaining"]
            if labels[:2] in ("DI", "ID"):
                change = outcome(labels[:2], [(v[0], v[2]) for v in record["pair"]])
            else:
                change = {"excluded": 1}
            counts.update(change)
            if tag == "S":
                totals["short"].update(change)
    print("Questions with a shared four-word phrase", rates(totals["shared"]))
    print("Remaining questions", rates(totals["remaining"]))
    print("Of which fewer than four words", rates(totals["short"]))
    return totals


def earlier_cases(folder, extra):
    from tools import detail_eval, detail_audit
    for tag, q, texts, scores, code in detail_audit.earlier(folder):
        yield ("fiction" if tag == "fiction" else "development"), q, texts, scores, code
    studies = (detail_eval, previous.prior, previous)
    for study in (studies + (first,) if extra else studies):
        pages, key = study.locked()
        fetched, batches = study.select(folder)
        require(fetched == pages, "Prior FAQ changed")
        saved = json.loads(study.RECORD.read_bytes())
        for site, batch in batches.items():
            for i, (q, texts) in enumerate(batch):
                for kind, ids in study.CONTEXTS.items():
                    tag = "development" if kind == "pair" else kind
                    yield (tag, q, [texts[j] for j in ids], [saved[site][i]["scores"][j] for j in ids],
                           "".join(key["triples"][site][i][j] for j in ids))


def development(folder, extra):
    reference = booking_review.review if extra else booking_review.detail_review.review
    expand = implication_review.expand if extra else booking_review.expand
    total, affected, unique = Counter(), Counter(), set()
    seen = set()
    groups = {name: Counter() for name in ("development", "fiction")}
    for tag, q, texts, raw, code in earlier_cases(folder, extra):
        lines, scores = dict(enumerate(texts)), dict(enumerate(raw))
        pairs = []
        total[tag] += 1
        if tag in groups:
            seen.update(phrases(q))
        for i, text in lines.items():
            before = reference(q, lines, [i], scores)
            after = expand(before, q, lines, scores)
            require(after.visible == before.visible and after.scoped == before.scoped, "Lost context")
            pairs.append([before.paired, after.paired])
            if before.paired != after.paired:
                require(before.paired and code[i] == "D" and tag != "fiction",
                        "Useful or uncertain previous decision changed")
                unique.add((q, text))
                affected[tag] += 1
        if tag in groups and code in ("DI", "ID"):
            groups[tag].update(outcome(code, pairs))
    print("Earlier", dict(total), dict(affected), len(unique), "distinct false prompts removed")
    for tag, c in groups.items():
        print(tag, rates(c))
    require((total["development"], groups["development"]["n"], total["fiction"], len(unique)) ==
            ((1057, 864, 48, 8) if extra else (919, 759, 48, 18)), "Historical comparison drift")
    return seen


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
                before = booking_review.detail_review.review(query, text, ids, scores)
                after = booking_review.expand(before, query, text, scores)
                require(before == after == implication_review.expand(after, query, text, scores),
                        "Changed practice evidence at "+qid)
                checks += 1
    require(checks == 1994, "Changed practice coverage")
    print("Earlier practice selections preserved", checks)


def diagnose(batches, rows, key):
    """Describe existing prompts. Never supply these labels to a decision function."""
    reasons = {name: Counter() for name in ("useful", "false", "indirect false")}
    for site, batch in batches.items():
        for i, (q, passages) in enumerate(batch):
            record = rows[site][i]
            code = key["triples"][site][i]
            for name in ("pair", "three"):
                if name == "pair" and code[:2] not in ("DI", "ID"):
                    continue
                ids = first.CONTEXTS[name]
                lines = {k: passages[k] for k in ids}
                scores = {k: record["scores"][k] for k in ids}
                for j, flags in zip(ids, record[name], strict=True):
                    if not flags[2]:
                        continue
                    if name == "three" and [i+1, j+1] not in key["indirect"][site]:
                        continue
                    result = booking_review.review(q, lines, [j], scores)
                    require(result.paired, "Unexpected prompt during diagnosis")
                    category = "indirect false" if name == "three" else "useful" if code[j] == "I" else "false"
                    reason = ("conditions" if result.scoped.prompts or result.scoped.preferred is not None
                              else "comparison" if result.compare is not None else "detail")
                    reasons[category][reason] += 1
    print("Primary prompt types and separate indirect subset", {k: dict(v) for k, v in reasons.items()})
    return reasons


def score_agreement(rows, key):
    """Count what would disappear if both nonnegative model scores overrode a prompt."""
    risk = Counter()
    for site, batch in rows.items():
        for i, record in enumerate(batch):
            code = key["triples"][site][i][:2]
            if code not in ("DI", "ID"):
                continue
            for j, flags in enumerate(record["pair"]):
                if flags[2] and min(record["scores"][j]) >= 0:
                    risk[code[j]] += 1
    print("Both scores nonnegative on a warning", dict(risk))
    return risk


def replay(study, folder, pages, key, historical=None):
    current, batches = study.select(folder)
    require(current == pages, "Page drift")
    if historical is not None:
        require(overlap(batches, historical) == overlap_record(study), "Phrase overlap changed")
        print("Verified four-word overlap from earlier and current questions")
    rows = json.loads(study.RECORD.read_bytes())
    count = 0
    for site, batch in batches.items():
        for i, (q, passages) in enumerate(batch):
            record = rows[site][i]
            for name, ids in study.CONTEXTS.items():
                lines = {str(j): passages[j] for j in ids}
                scores = {str(j): record["scores"][j] for j in ids}
                for j, flags in zip(ids, record[name], strict=True):
                    result = editor.intent_view(q, lines, [str(j)], scores, booking=True)[0]
                    chosen = (str(j),)
                    check = implication_review.expand(result, q, lines, scores) if study is second else result
                    require(result.paired == flags[0 if study is second else 2] and check.paired == flags[2]
                            and result.scoped.original.selected == chosen,
                            "Interface differs at "+site)
                    count += 1
    print("Reproduced", count, "individual selections")
    reasons = diagnose(batches, rows, key)
    require((reasons["false"]["detail"], reasons["indirect false"]["comparison"]) ==
            ((14, 9) if study is first else (7, 0)), "Prompt mechanism changed")
    require(count == (966 if study is first else 553), "Selection coverage drift")
    if study is second:
        # Exploratory transfer check. Measure the first booking rule against the old
        # detail reader on the second panel. Do not mix this with either primary trial.
        transfer = first.calculate(batches, saved=rows)
        groups, totals, changes, *_ = first.grade(transfer, pages, key)
        print("First rule on second sample, exploratory", rates(groups["all"]), changes)
        require(totals["three"]["avoided"] == 1 and not groups["all"]["avoided_false"]
                and all(not (x["lost"] or x["uncertain"] or x["added"]) for x in totals.values()),
                "Transfer decision drift")


OVERLAP = "data/booking-overlap.json"
PINS = {
    OVERLAP: "d86434e94088debe9c8ccb3e9cfd6dd268eb423ea86d56153fb933924cd609dc",
    "data/implication-scores.json": "5253f2fc12429ff61f8d5210b595a01c981b2cd9d6ebe23466704db8fa5a0f97",
    "tools/implication_eval.py": "bf393df09ef202a60f79ee7410fe348d739caae6b81a48c7bcce10f6d2b1bfe5",
}


def overlap_record(study):
    return json.loads((ROOT / OVERLAP).read_bytes())[study.PANEL.stem]


def summarize(study):
    pages, key = study.locked()
    rows = json.loads(study.RECORD.read_bytes())
    groups, sides, changes, _, indirect = study.grade(rows, pages, key)
    c = groups["all"]
    risk = score_agreement(rows, key)
    require((risk["I"], risk["D"]) == ((1, 4) if study is first else (0, 4)), "Score agreement drift")
    print("Overall", rates(c))
    split = split_counts(overlap_record(study), key, rows)
    require(split["shared"]+split["remaining"] == c, "Overlap counts do not reconcile")
    for name in ("booking", "focus", "control"):
        print(name, rates(groups[name]))
    require(not target(c) and not c["lost"] and not c["gained"], "Target or recall changed")
    for kind, counts in sides.items():
        require(counts["lost"] == counts["added"] == counts["uncertain"] == 0, "Decision drift")
        print(kind, "setting. Insufficient passages, earlier and current warnings", counts["I"],
              counts["old_I"], counts["new_I"])
    print("Indirect, three passages", dict(indirect["three"]))
    print("At", c["hits"], "useful warnings the 95% limit is", c["hits"]//19, "false prompts.")
    if study is first:
        require(first.release(groups, sides) and (c["n"], c["hits"], c["old_false"], c["false"]) ==
                (105, 63, 22, 18), "Booking check no longer qualifies")
        _, rank, *_ = first.grade(rows, pages, key, method=1)
        require(rank["neither"]["lost"] == 1, "Rank-only behavior changed")
        require(len({site for site, _, name, _, _ in changes if name == "pair"}) == 4,
                "Distinct site count changed")
        for site in first.SITES:
            rest = c-groups[site]
            require(rest["false"] < rest["old_false"] and rest["hits"] == rest["old_hits"],
                    "Improvement depends on one site")
    else:
        counts, matches = second.matches(rows, key)
        print("Text pattern matches", dict(matches), "out of", dict(counts))
        require(not second.release(groups, sides, indirect) and not changes and
                (c["n"], c["hits"], c["false"], counts["indirect"], matches["indirect"]) ==
                (55, 28, 8, 12, 0), "Indirect experiment changed")
    return pages, key


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, help="Also replay both editors on archived FAQ files")
    parser.add_argument("--development", type=Path, help="Recheck earlier FAQ panels in this folder")
    args = parser.parse_args()
    fare_eval.pinned(PINS)
    sites = [urlsplit(url).hostname.removeprefix("www.") for s in (first, second) for url in s.SITES.values()]
    require(len(set(sites)) == len(sites) == 20, "Repeated website")
    practice()
    for study in (first, second):
        print("Booking facts" if study is first else "Indirect transaction evidence")
        pages, key = summarize(study)
        historical = development(args.development, study is second) if args.development else None
        if args.local:
            replay(study, args.local, pages, key, historical)
    print("Booking check available by request. Indirect extension remains experimental.")


if __name__ == "__main__":
    run()
