"""Recompute the queue and count reviewed, overlooked and unrelated sentences."""
from collections import Counter
import argparse
import hashlib
import json
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import desk
import engine
from review_value import EQUIPMENT, additional
from tools import replay, retrieve

REPORT = ROOT / "data/impact.json"


def audit():
    corpus = retrieve.evaluate()
    trace = desk.read("sprite-trace.json")
    series = replay.observations(trace)
    checks = Counter(t["connector"] for t in trace)
    cases = []
    changes = []
    for station, steps in series.items():
        for i, state in enumerate(steps):
            for lead in additional(state, state["drafts"]):
                changes.append(dict(station=station, step=i, **lead))
        view = steps[1]
        answer = corpus["stations"][station]
        if view["at"] != answer["at"]:
            raise ValueError("Reference version changed")
        docs = view["drafts"]
        all_ids = {d["id"] for d in docs}
        aliases = {d["id"] for d in docs if d["basis"]}
        original = {d["id"] for d in docs if d["action"] != "unchanged"}
        extra = additional(view, docs)
        if aliases != set(answer["id_alias"]) or not aliases <= original:
            raise ValueError("Lost an existing line")
        third = {d["id"] for d in docs if d["retrieval"] and d["retrieval"]["position"] <= 3}
        words = {d["id"] for d in docs if EQUIPMENT.search(d["text"])}
        simple = {d["id"] for d in docs if d["id"] in words and not re.search(r"\d", d["text"])}
        methods = dict(all=all_ids, number=answer["id_only"], place=aliases,
                       previous=original, three=aliases | third, words=aliases | words, simple=aliases | simple,
                       revised=original | {r["id"] for r in extra})
        cases.append(dict(station=station, name=engine.CASES[station]["name"],
                          at=view["at"], version=view["version"], expected=answer["expected"],
                          methods={k: sorted(v) for k, v in methods.items()},
                          ranks={d["id"]: d["retrieval"]["position"] for d in docs if d["retrieval"]},
                          holds=sorted(d["id"] for d in docs if d["action"] == "hold")))
    universe = {d["id"] for d in desk.DRAFTS}
    expected = {key for c in cases for key in c["expected"]}
    if len(universe) != sum(len(c["methods"]["all"]) for c in cases) or len(expected) != corpus["expected"]:
        raise ValueError("Missing or repeated station draft")
    measures = {}
    for method in cases[0]["methods"]:
        selected = {i for c in cases for i in c["methods"][method]}
        if not selected <= universe:
            raise ValueError("Unrecognized ID")
        measures[method] = dict(lines=len(selected),
            original=retrieve.metrics(selected, expected, universe),
            strict=retrieve.metrics(selected, expected - retrieve.AMBIGUOUS, universe))
    return dict(corpus=corpus["corpus"], observations=len(trace), connector=dict(checks),
                changes=changes, expected=len(expected), ambiguous=sorted(retrieve.AMBIGUOUS),
                cases=cases, methods=measures)


def controls(inputs=None):
    """Fixed labels and local capture option for the four German control notices."""
    import map_reader
    manifest = desk.read("controls18.json")
    if len(manifest) != 4 or len({r["sha256"] for r in manifest}) != 4 or any(r["expected"] for r in manifest):
        raise ValueError("Unexpected controls")
    if inputs:
        captures = json.loads(inputs.read_bytes())
        weights = map_reader.load()
        for row, original in zip(captures, manifest, strict=True):
            text = row.pop("text")
            if dict(row, sha256=hashlib.sha256(text.encode()).hexdigest()) != original:
                raise ValueError("Source changed")
            if map_reader.predict(text, weights)["scores"]:
                raise ValueError("Candidate mentions changed on control " + original["id"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--controls", type=Path)
    args = parser.parse_args()
    controls(args.controls)
    result = audit()
    if args.write:
        REPORT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    if result != desk.read("impact.json"):
        raise ValueError("Recorded review counts differ.")
    for key, row in result["methods"].items():
        m = row["original"]
        print(key, "lines", row["lines"], "correct", m["tp"], "extras", m["fp"], "misses", m["fn"])
