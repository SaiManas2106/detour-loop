"""Measure how much grouped validation relies on shared classifier inputs."""
from collections import Counter
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.train_clauses import cm, fit, folds, samples, simple

REPORT = ROOT / "data" / "clause-novelty.json"


def vector(row):
    return cm.features(row[2])


def disjoint(rows, *, family=False):
    """Keep an entire family or a distinct feature vector out of each fit."""
    if family:
        splits = folds(rows, 0)
    else:
        splits = ((key, rows, [r for r in rows if vector(r) == key])
                  for key in sorted({vector(r) for r in rows}))
    for key, train, test in splits:
        excluded = {vector(row) for row in test}
        yield key, [row for row in train if vector(row) not in excluded], test


def overlap(rows, dim):
    shared = 0
    for _, train, test in folds(rows, dim):
        inputs = {vector(r) for r in train}
        shared += sum(vector(r) in inputs for r in test)
    return shared


def measure(rows, *, family=False, score=None):
    """Keep the original evaluation population fixed when expanding training."""
    allowed = set(rows if score is None else score)
    counts, confusion = Counter(), Counter()
    changes = {}
    seen = []
    sizes = []
    for _, train, test in disjoint(rows, family=family):
        selected = [r for r in test if r in allowed]
        if not selected:
            continue
        if {vector(r) for r in train} & {vector(r) for r in test}:
            raise ValueError("Shared inputs")
        sizes.append(len(train))
        w = fit(train)
        for row in selected:
            seen.append(row)
            keys, truth = vector(row), row[-1]
            guess = cm.classify(keys, w)
            counts["errors"] += guess != truth
            counts["cue_errors"] += simple(keys) != truth
            counts["correct_ride"] += guess == truth == "ride"
            counts["extra_ride"] += guess == "ride" and truth != "ride"
            counts["missed_ride"] += guess != "ride" and truth == "ride"
            if guess != truth:
                confusion[truth + " to " + guess] += 1
            if not family:
                changes[keys, truth] = guess
    if Counter(seen) != Counter(r for r in rows if r in allowed):
        raise ValueError("Scores must cover the selected population exactly once")
    result = dict(examples=len(seen), folds=len(sizes), min_fit=min(sizes),
                  max_fit=max(sizes), **counts, confusion=dict(sorted(confusion.items())))
    if not family:
        result.update(distinct=len(changes),
                      distinct_errors=sum(truth != guess for (_, truth), guess in changes.items()))
    return result


def rebuild():
    original, full = list(samples(expanded=False)), list(samples())
    if not set(original) <= set(full):
        raise ValueError("Original evaluation examples changed")
    return dict(family_overlap=overlap(full, 0), language_overlap=overlap(full, 1),
                original=measure(original), original_with_expansion=measure(full, score=original),
                expanded=measure(full), family_and_vector=measure(full, family=True))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    report = rebuild()
    if args.record:
        with REPORT.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(report, out, indent=2)
            out.write("\n")
    if json.loads(REPORT.read_bytes()) != report:
        raise ValueError("Unseen feature comparison changed")
    for title, row in report.items():
        print(title, row)
