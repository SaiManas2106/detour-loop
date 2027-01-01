"""Inspect both recorded Pinecone results locally. Never change rank, citations or holds."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.shift_demo import audit, RECEIPT, require
from single_passage import verify
from evidence_parts import parts

LOG = ROOT / "data" / "single-search.json"


def searches():
    raw = audit.RESULT.read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == RECEIPT, "Retrieval record changed")
    result, state = audit.replay(json.loads(raw))
    bundle, key = audit.locked()
    data = {}
    for id_, q in sorted(bundle["questions"].items()):
        pool = bundle["pools"][q["station"]][0]
        ids = result["orders"][id_]["meaning"]
        require(len(set(ids)) == 2, "Two distinct lines required")
        data[id_] = (q["query"], {k: pool[k]["text"] for k in ids})
    return data, key, state


def measure(data, folder):
    from semantic_review import Verifier
    from answerability import Reader
    from passage_judge import Judge
    model, reader, judge = Verifier.open(folder), Reader(folder), Judge(folder)
    results = {}
    for id_, (q, lines) in data.items():
        scores = model.scores(q, lines)
        results[id_] = {k: [list(scores[k]), reader(q, t), judge(q, t)] for k, t in lines.items()}
    return results


PINS = {
    "single-search.json": "66117fb3ccb9bed3c4a98885d1ef17ac8ba606c7084f750f16edae17d3db58c0",
    "single-parts.json": "924c25c4014a51a298fadc0f77a6aac2c16a865cce3986128fd27735c3ad2bbc",
}


def stored(file):
    raw = LOG.with_name(file).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == PINS[file], "Changed answer record")
    return json.loads(raw)


def statuses(data, scores):
    require(data.keys() == scores.keys(), "Different questions")
    results = {}
    for id_, (q, lines) in data.items():
        require(list(lines) == list(scores[id_]), "Different retrieval order")
        results[id_] = {k: verify(q, t, *scores[id_][k]).status for k, t in lines.items()}
    return results


def fragments(data):
    return {f"{id_}.{i}": (part, lines) for id_, (q, lines) in data.items()
            for i, part in enumerate(parts(q), 1)}


def run(models=None, example=None):
    data, key, state = searches()
    sub = fragments(data)
    full = statuses(data, stored("single-search.json"))
    partial = statuses(sub, stored("single-parts.json"))
    if models:
        require(statuses(data, measure(data, models)) == full, "Whole question status changed")
        require(statuses(sub, measure(sub, models)) == partial, "Fragment status changed")
    counts, weak, other = Counter(), Counter(), Counter()
    for id_, rows in full.items():
        for k, label in rows.items():
            group = "needed" if k in key[id_] else "extra" if key[id_] else "missing"
            counts[group] += 1
            if label == "weak":
                weak[group] += 1
                if any(partial[f"{id_}.{i}"][k] != "weak" for i, _ in enumerate(parts(data[id_][0]), 1)):
                    other[group] += 1
    print("Pinecone meaning, both slots", dict(counts))
    print("Weak on the whole question", dict(weak))
    print(len(sub)//2, "explicit splits. Weak on whole but not on every fragment", dict(other))
    require(counts == {"needed": 58, "extra": 22, "missing": 40} and
            weak == {"needed": 7, "extra": 9, "missing": 21}, "Retrieval comparison changed")
    if example:
        q, lines = data[example]
        print(example, q)
        for k, text in lines.items():
            print(k, text, "· Whole question", full[example][k])
            for i, part in enumerate(parts(q), 1):
                print("  Part", i, part, "·", partial[f"{example}.{i}"][k])
            if k in state["trials"]:
                pending = state["trials"][k]["reopened"]
                print("  After withdrawal, recheck", ", ".join(pending) or "no saved copies")
        print("Review all lines together. Partial evidence cannot clear a hold.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, help="Repeat local CPU inference from recorded rankings")
    parser.add_argument("--example", choices=[f"N{i:02}" for i in range(1, 61)])
    args = parser.parse_args()
    run(args.models, args.example)
