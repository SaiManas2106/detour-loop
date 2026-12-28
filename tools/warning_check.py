"""Replay authored warning contrasts and verify private regression inputs when available."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import map_reader
import notice_reader


def cases():
    for verb in ("Do not use", "Never take", "Don't use", "Avoid using"):
        for noun in ("lift", "elevator"):
            for i in ("61", "G7", "12"):
                prefix = "Detour: "
                yield f"{prefix}{verb} the {noun} {i}.", set()
                yield f"{prefix}{verb} the {noun} {i}. Use elevator 17.", {"17"}
                yield f"{prefix}Use the {noun} {i}.", {i}


def run(reader, rows):
    weights = reader.load()
    correct = extra = missed = 0
    predictions = []
    for text, expected in rows:
        result = reader.predict(text, weights)
        observed = set(result["model"])
        predictions.append(observed)
        correct += len(observed & expected)
        extra += len(observed - expected)
        missed += len(expected - observed)
    return (correct, extra, missed), predictions


def check(rows):
    baseline, old = run(map_reader, rows)
    revised, new = run(notice_reader, rows)
    for (_, expected), a, b in zip(rows, old, new, strict=True):
        if not (a & expected) <= b:
            raise ValueError("A previously correct reference was lost")
    print(len(rows), "cases. Correct / extra / missed", baseline, "->", revised)
    return baseline, revised


if __name__ == "__main__":
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("--captures", action="store_true")
    args = options.parse_args()
    if args.captures:
        from tools.map_study import sources
        actual = [(r["text"], set(r["expected"])) for group in sources() for r in group]
        if len(actual) != 249 or check(actual)[1] != (211, 0, 0):
            raise ValueError("Earlier results changed")
    old, new = check(list(cases()))
    if new[1] >= old[1] or new[2] > old[2]:
        raise ValueError("The direct warning check did not improve the test")
