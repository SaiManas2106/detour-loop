"""Audit the sealed inputs, replay the private restart, and compare equal reading budgets."""
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from citation_search import rank
from evidence_chain import separate
from fact_desk import FactDesk
from tools import shift_audit as earlier
from tools.witness_panel import capture, DATA, main, PINS, require, RESULT

CHANNELS = ("meaning", "text", "combined", "lexical")


def locked():
    main.pinned(PINS)
    data = capture.prepare()
    questions = data["questions"]
    labels = json.loads((DATA / "witness-key.json").read_bytes())
    original, key = earlier.locked()
    old = earlier.previous() + [dict(q, expected=key[k]) for k, q in original["questions"].items()]
    seen = {earlier.normalized(t) for q in old for t in (q["query"], *separate(q["query"]).parts)}
    pairs = {tuple(sorted(q["expected"])) for q in old if len(q["expected"]) == 2}
    for q in questions.values():
        phrase = earlier.normalized(q["query"])
        require(phrase and phrase not in seen, "Repeated question or component")
        seen.add(phrase)
    require(set(labels) == {k for k in questions if "." not in k} and len(labels) == 20,
            "Missing compound question")
    supported = 0
    for station, (pool, _) in data["pools"].items():
        rows = [v for k, v in labels.items() if questions[k]["station"] == station]
        require(len(rows) == 2 and any(None not in v["facts"] for v in rows), "Station imbalance")
        for v in rows:
            facts = v["facts"]
            require(len(facts) == len(set(facts)) == 2 and (set(facts)-{None}) <= set(pool),
                    "Crossed or missing reference")
            require(all(i in (1, 2) and facts[i-1] for i in v["indirect"]), "Invalid indirect marker")
            if None not in facts:
                pair = tuple(sorted(facts))
                require(pair not in pairs, "Repeated evidence pair")
                pairs.add(pair)
                supported += 1
    require(supported == 15, "Changed answerability")
    return data, labels, old


def ranking(data, path):
    record = json.loads(RESULT.read_bytes())
    hits = capture.collect(path, data, "recorded", lambda q, *_: record["collect"][q["id"]])
    receipt = capture.resume(path, data, "recorded")
    require(record == dict(inputs=capture.PIN, collect=hits, resume=receipt), "Restart receipt changed")
    result = {}
    with FactDesk(path, mode="recorded", **data) as desk:
        for k, q in data["questions"].items():
            pool = data["pools"][q["station"]][0]
            r = rank(hits[k], pool)
            result[k] = {name: list(getattr(r, name)) for name in CHANNELS[:-1]}
            result[k]["lexical"] = [d["id"] for d in earlier.wide_eval.bm25(q["query"], pool)]
        for k in desk.groups:
            comparison = desk.review(k)["comparison"]
            for name in CHANNELS[:-1]:
                whole, parts = choices(result, k, name)
                require(comparison[name] == dict(whole=whole, split=list(dict.fromkeys(sum(parts, [])))),
                        "Displayed choice mismatch")
    return result


def choices(table, key, channel):
    return table[key][channel][:2], [table[f"{key}.{i}"][channel][:1] for i in (1, 2)]


def tally(table, labels, channel):
    whole, split, facts, false, missing = set(), set(), 0, 0, []
    for key, label in labels.items():
        first, separate_hits = choices(table, key, channel)
        ids = label["facts"]
        if set(ids) <= set(first):
            whole.add(key)
        if set(ids) <= set(sum(separate_hits, [])):
            split.add(key)
        for i, (wanted, displayed) in enumerate(zip(ids, separate_hits, strict=True), 1):
            if wanted is None:
                false += bool(displayed)
            elif wanted in displayed:
                facts += 1
            else:
                missing.append(f"{key}.{i}")
    return dict(whole=len(whole), split=len(split), gained=sorted(split-whole), lost=sorted(whole-split),
                facts=facts, missing=missing, unsupported=false)


def audit():
    data, labels, old = locked()
    with tempfile.TemporaryDirectory() as work:
        result = ranking(data, Path(work) / "edition")
    return result, labels, old


if __name__ == "__main__":
    table, labels, old = audit()
    data = capture.prepare()
    questions = {k: data["questions"][k] for k in labels}
    print(len(old), "earlier questions", earlier.overlap(dict(questions=questions), old))
    for channel in CHANNELS:
        print(channel, tally(table, labels, channel))
