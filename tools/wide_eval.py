"""Replay both orderings on the same station-specific pool of twelve lines."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.wide_capture import FILES, INPUTS, load
from tools.lookup_eval import counts, ranking
import draft_match
import station_search

DATA = ROOT / "data"
METHODS = ("raw", "previous", "selected", "bm25", "local_previous", "local_selected")


def bm25(query, pool):
    """Plain station-local BM25, k1=1.2, b=0.75. Stable ties follow file order."""
    def tokens(text):
        return re.findall(r"\w+", text.casefold())
    terms = list(dict.fromkeys(tokens(query)))
    vectors = {k: Counter(tokens(d["text"])) for k, d in pool.items()}
    avg = sum(sum(v.values()) for v in vectors.values()) / len(pool)
    df = Counter(t for v in vectors.values() for t in v)
    scores = {}
    for key, v in vectors.items():
        scale = 1.2 * (0.25 + 0.75 * sum(v.values()) / avg)
        scores[key] = sum(
            math.log(1 + (len(pool) - df[t] + 0.5) / (df[t] + 0.5)) *
            v[t] * 2.2 / (v[t] + scale) for t in terms)
    return [{"id": k} for k in sorted(scores, key=scores.get, reverse=True)]


def predict(query, pool, found):
    if (len(pool) != 12 or len(found) != 12 or {r["id"] for r in found} != set(pool)
            or len({d["station"] for d in pool.values()}) != 1):
        raise ValueError("Require one complete station")
    for clause in ("bm25", "semantic"):
        ranking(found, clause)
    local = bm25(query, pool)
    result = {}
    for prefix, rows, raw in (("", found, "raw"), ("local_", local, "bm25")):
        result[raw] = [r["id"] for r in rows[:2]]
        for name, selector in (("previous", draft_match.select), ("selected", station_search.select)):
            picks = selector(query, pool, rows)
            ids = [r["id"] for r in picks]
            if len(ids) > 2 or len(set(ids)) != len(ids) or set(ids) - pool.keys():
                raise ValueError("Invalid shortlist")
            result[prefix + name] = ids
            if not prefix and name == "selected":
                result["evidence"] = [r["evidence"] for r in picks]
    return result


def compare(rows):
    results = {method: counts(rows, method) for method in METHODS}
    for ref, new in (("previous", "selected"), ("raw", "selected"),
                     ("local_previous", "local_selected"), ("bm25", "local_selected")):
        diff = {"lost": {}, "added": {}}
        for r in rows:
            expected = set(r["expected"])
            for name, a, b in (("lost", ref, new), ("added", new, ref)):
                links = (expected & set(r[a])) - set(r[b])
                if links:
                    diff[name][r["id"]] = sorted(links)
        results[f"vs_{ref}"] = diff
    return results


def evaluate(split):
    docs, qs, source = load(split)
    record = json.loads((DATA / f"wide-{split}-hits.json").read_bytes())
    if (record["corpus"] != source or record["inputs_sha256"] != INPUTS[split]
            or set(record["hits"]) != {q["id"] for q in qs}):
        raise ValueError("Changed inputs or incomplete snapshot")
    rows = []
    for q in qs:
        pool = {k: d for k, d in docs.items() if d["station"] == q["station"]}
        prediction = predict(q["query"], pool, record["hits"][q["id"]])
        rows.append(dict(id=q["id"], station=q["station"], expected=q["expected"], **prediction))
    stations = {}
    for station in sorted({q["station"] for q in qs}):
        group = [r for r in rows if r["station"] == station]
        if sorted(len(r["expected"]) for r in group) != [0, 0, 0, 1, 1, 1, 2, 2]:
            raise ValueError("Unexpected distribution of references")
        stations[station] = {m: counts(group, m) for m in METHODS}
    return dict(sha256=FILES[split], stations=stations, summary=compare(rows), results=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=FILES)
    parser.add_argument("--record", action="store_true", help="Save a first run without overwriting")
    args = parser.parse_args()
    for split in ([args.split] if args.split else FILES):
        result = evaluate(split)
        path = DATA / f"wide-{split}-scores.json"
        if args.record:
            with path.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(result, f, indent=2)
                f.write("\n")
        if result != json.loads(path.read_bytes()):
            raise ValueError(f"{split} results changed")
        for method in METHODS:
            c = result["summary"][method]
            print(split, method, "correct", c["correct"], "extra", c["extra"],
                  "missed", c["missed"], "unsupported", c["unsupported"])
        print(split, "verified", len(result["results"]), "questions against all station drafts")


if __name__ == "__main__":
    main()
