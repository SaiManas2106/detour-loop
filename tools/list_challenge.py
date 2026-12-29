"""A diagnostic for role binding. All notices and drafts here are invented."""
from collections import defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import assistance_review as reader
from tools import regional_check

# Rotate IDs between subject, alternative, unrelated number and the last position.
# One family is one pattern, regardless of how many IDs are substituted.
SETS = (("28", "63", "91", "17"), ("008", "033", "072", "045"))


def variants(a, b, c, d):
    yield "pair", f"Elevators {a} and {b} are closed. Please use lift {c} at exit {d}.", [c], [a, b]
    yield "ampersand", f"Lifts #{a} & #{b} remain unavailable. Take elevator {c}.", [c], [a, b]
    yield "comma", f"Lifts {a}, {b}, and {c} are out of service. Use elevator {d}.", [d], [a, b, c]
    yield "no-id", f"Elevators {a} and {b} are unavailable. Use the other lift on platform {c}.", [], [a, b]
    yield "conditional", f"If lifts {a} and {b} are closed, contact station staff.", [], []
    yield "working", f"Lifts {a} & {b} are working. Platform {c} is closed.", [], []
    yield "after-noun", f"請改搭電梯{a}、{b}、{c}號。", [a, b, c], []
    yield "before-noun", f"請改搭{a}、{b}、{c}號電梯。", [a, b, c], []
    yield "two-lists", f"{a}、{b}號電梯暫停使用。請改搭電梯{c}、{d}號。", [c, d], [a, b]
    yield "staff", f"請改搭電梯{a}、{b}號，僅限員工使用。", [], []


def cases():
    for s, codes in enumerate(SETS):
        for i in range(len(codes)):
            for name, text, good, bad in variants(*(codes[i:] + codes[:i])):
                yield dict(id=f"{name}-{s}-{i}", family=name, expected=good, affected=bad), text


def run(candidate=reader.predict):
    weights = reader.load()
    observed = defaultdict(list)
    for label, text in cases():
        for name, predict in (("before", reader.predict_before_lists), ("current", candidate)):
            result = regional_check.observe(label, text, predict, weights)
            observed[name].append((label, result))
    rows = [label for label, _ in observed["current"]]
    lost = regional_check.lost(rows, *[[r for _, r in pairs] for pairs in observed.values()])
    report = {"lost": lost}
    for name, pairs in observed.items():
        families = defaultdict(list)
        for label, result in pairs:
            families[label["family"]].append((label, result))
        def counts(group):
            data = regional_check.measure(group)
            # Rotations are dependent. Do not assign statistical intervals.
            return {k: v for k, v in data.items() if not k.endswith("_interval")}
        report[name] = dict(all=counts(pairs), families={k: counts(v) for k, v in families.items()})
    return report


if __name__ == "__main__":
    first = run(reader.predict_list_first)
    if json.loads((ROOT / "data/assistance-rotation.json").read_bytes()) != first:
        raise ValueError("Check first paired results on controlled role rotations")
    result = run()
    if json.loads((ROOT / "data/assistance-rotation-retest.json").read_bytes()) != result:
        raise ValueError("Check paired results on controlled role rotations")
    if result["lost"] or result["current"]["all"]["missed"] or result["current"]["all"]["extra"]:
        raise ValueError("Missing or extra IDs on role rotations")
    print("Invented role rotations. Previous hits lost", len(result["lost"]))
    for label in ("before", "current"):
        print(label, result[label]["all"])
