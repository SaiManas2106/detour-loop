"""Frozen scoring for new questions on known drafts. The scoring program stays off the Sprite."""
import argparse
from difflib import SequenceMatcher
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from citation_search import rank
from tools import followup, shift_capture as capture, wide_eval

DATA = ROOT / "data"
RESULT = DATA / "shift-run.json"
PINS = {
    "data/shift-questions.json": "0c8ea1709feb8613b23a640aafa278aa40e68e6f073e13ed2f4cda7cd40ec267",
    "data/shift-key.json": "88dca12ec0e92c062182a4ea4acddbe729a0b6b1dab0f9d24475db1acd4a4ab8",
    "citation_search.py": "b6f35d4e6e35f80253feb37a619ff4df28bf6e028a3b3e99688c4a4dd52dfcf8",
    "citation_watch.py": "0df96bde9cc1a3c8db607da5ce80b2f836bc19ec48700b88c360978c4c8442ce",
    "pinecone_gateway.py": "ab16af50dbb1011f5685d48e8fd7e8a55f0c0a279680ea7ed2383c8b29362f32",
    "tools/wide_eval.py": "e901debe68228620216d2eefb905b4153ac24cd4ed079c6a069dcb78cb353936",
    "tools/shift_capture.py": "558d2bfa4f6f233b74d2ce57fd0b6baf31ca6ff7ac9cd5f616049461a6d1d0ec",
}
METHODS = ("local", "text", "meaning", "hybrid", "ties")
require = capture.require


def previous():
    _, older = followup.groups()
    older += followup.prompts()[0]
    for name in ("editor-queries", "editor-challenge", "fresh-search", "final-search",
                 "transfer-search", "release-search"):
        older += json.loads((DATA / (name + ".json")).read_bytes())
    require(len(older) == 262, "Review the previous panel")
    return older


def normalized(query):
    return " ".join(re.findall(r"\w+", query.casefold()))


def check_split(bundle, labels, old):
    questions, pools = bundle["questions"], bundle["pools"]
    require(questions.keys() == labels.keys() and len(questions) == 60 and len(pools) == 10, "Incomplete panel")
    seen = {normalized(q["query"]) for q in old}
    pairs = {tuple(sorted(q["expected"])) for q in old if len(q["expected"]) == 2}
    for st, (pool, _) in pools.items():
        rows = [k for k, q in questions.items() if q["station"] == st]
        require(sorted(len(labels[k]) for k in rows) == [0, 0, 1, 1, 2, 2], "Wrong mix")
        for key in rows:
            truth = labels[key]
            require(len(truth) == len(set(truth)) and set(truth) <= pool.keys(), "Crossed or repeated reference")
            if len(truth) == 2:
                pair = tuple(sorted(truth))
                require(pair not in pairs, "Repeated evidence pair")
                pairs.add(pair)
            text = normalized(questions[key]["query"])
            require(text and text not in seen, "Repeated question")
            seen.add(text)


def overlap(bundle, old):
    current = [normalized(q["query"]) for q in bundle["questions"].values()]
    earlier = [normalized(q["query"]) for q in old]
    tokens = {x: set(x.split()) for x in current + earlier}
    def compare(pairs):
        word, char = 0, 0
        for a, b in pairs:
            w = len(tokens[a] & tokens[b]) / len(tokens[a] | tokens[b])
            word = max(word, w)
            sim = SequenceMatcher(None, a, b, autojunk=False)
            if sim.real_quick_ratio() > char and sim.quick_ratio() > char:
                char = max(char, sim.ratio())
        return dict(jaccard=round(word, 4), sequence=round(char, 4))
    return dict(prior=compare((a, b) for a in current for b in earlier),
                within=compare((a, b) for i, a in enumerate(current) for b in current[:i]))


def locked():
    for path, target in PINS.items():
        data = (ROOT / path).read_bytes().replace(b"\r\n", b"\n")
        require(sha256(data).hexdigest() == target, "Frozen file changed " + path)
    bundle, key = capture.prepare(), json.loads((DATA / "shift-key.json").read_bytes())
    check_split(bundle, key, previous())
    return bundle, key


def order(question, pool, hits):
    """No answer key, human signals, score rounding, threshold tuning or padding."""
    r = rank(hits, pool)
    return dict(local=[x["id"] for x in wide_eval.bm25(question["query"], pool)[:2]],
                text=list(r.text[:2]), meaning=list(r.meaning[:2]),
                hybrid=list(r.combined[:2]), ties=list(r.first_read))


def grade(orders, labels):
    base = {k for k in orders if labels[k] and set(labels[k]) <= set(orders[k]["local"])}
    result = {}
    for method in METHODS:
        completed, missed = set(), []
        found = opened = unsupported = single = pairs = 0
        for key, lists in orders.items():
            wanted = set(labels[key])
            shown = set(lists[method])
            require(len(shown) == len(lists[method]), "Repeated line")
            found += len(shown & wanted)
            opened += len(shown)
            unsupported += 0 if wanted else len(shown)
            if wanted and wanted <= shown:
                completed.add(key)
                single += int(len(wanted) == 1)
                pairs += int(len(wanted) == 2)
            missed.extend([[key, line] for line in sorted(wanted - shown)])
        result[method] = dict(complete=len(completed), one=single, pair=pairs, found=found, shown=opened,
                              absent_lines=unsupported, missed=missed,
                              won=sorted(completed - base), lost=sorted(base - completed))
    return result


def compare(bundle, hits, labels):
    queries, pools = bundle["questions"], bundle["pools"]
    require(hits.keys() == queries.keys(), "Missing or extra response")
    results = {k: order(q, pools[q["station"]][0], hits[k]) for k, q in queries.items()}
    by_station = {s: grade({k: r for k, r in results.items() if queries[k]["station"] == s}, labels)
                  for s in pools}
    return dict(overall=grade(results, labels), stations=by_station, orders=results)


def replay(record=None):
    bundle, labels = locked()
    if record is None:
        record = json.loads(RESULT.read_bytes())
    require(set(record) == {"inputs", "collect", "resume"} and record["inputs"] == capture.PIN,
            "Check receipt and question digest")
    hits = record["collect"]
    results = compare(bundle, hits, labels)
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "check.sqlite"
        capture.collect(path, bundle, "recorded", lambda q, *_: hits[q["id"]])
        required = capture.resume(path, bundle, "recorded")
        require(record["resume"] == required, "Different citation or restart state")
    return results, required


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screen", action="store_true", help="Only check the new questions and labels")
    args = parser.parse_args()
    draft, _ = locked()
    print("60 new questions, 262 previous, 20 new evidence pairs", overlap(draft, previous()))
    if not args.screen:
        analysis, restart = replay()
        for name, row in analysis["overall"].items():
            print(name, json.dumps(row))
        print("Restart", restart["reused"], "reused", restart["trials"])
