"""Reproduce the CPU model and leave whole languages or phrase families out."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import clause_model as cm
from tools.clause_examples import samples


def fit(rows):
    # Collapse identical feature sets for speed. Weight each observation once.
    counts = Counter((cm.features(t), label) for _, _, t, label in rows)
    w = {k: dict.fromkeys(cm.CLASSES, 0.) for k in ("bias", *cm.CUES)}
    for epoch in range(260):
        gradient = {k: {y: -0.10 * v for y, v in coefs.items()} for k, coefs in w.items()}
        for (keys, truth), count in counts.items():
            for y, p in cm.probabilities(keys, w).items():
                error = count * ((truth == y) - p)
                for k in keys:
                    gradient[k][y] += error
        for k in w:
            for y in cm.CLASSES:
                w[k][y] += 0.045 * gradient[k][y]
    return {k: {y: round(v, 7) for y, v in weights.items()} for k, weights in w.items()}


def simple(keys):
    for cue, name in (("fault", "closed"), ("freight", "goods"), ("crew", "staff"),
                      ("action", "ride"), ("substitute", "ride")):
        if cue in keys:
            return name
    return "other"


def folds(rows, dimension):
    groups = sorted({row[dimension] for row in rows})
    for key in groups:
        train = [r for r in rows if r[dimension] != key]
        test = [r for r in rows if r[dimension] == key]
        yield key, train, test


def cross_validate(rows, dimension, scored=None):
    errors = {}
    allowed = set(rows if scored is None else scored)
    for key, train, test in folds(rows, dimension):
        test = [r for r in test if r in allowed]
        if not test:
            continue
        w = fit(train)
        wrong = sum(cm.classify(cm.features(text), w) != y for _, _, text, y in test)
        errors[key] = [wrong, len(test)]
    return errors


def rebuild():
    rows = list(samples())
    return dict(examples=len(rows), threshold=cm.MIN_SCORE, weights=fit(rows),
                baseline_errors=sum(simple(cm.features(t)) != y for _, _, t, y in rows),
                language_errors=cross_validate(rows, 1), family_errors=cross_validate(rows, 0),
                original_families=cross_validate(rows, 0, samples(expanded=False)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    saved = rebuild()
    if args.record:
        with cm.WEIGHTS.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(saved, out, indent=2)
            out.write("\n")
    if json.loads(cm.WEIGHTS.read_bytes()) != saved:
        raise ValueError("Rebuilt weights or grouped validation results differ")
    print("Clause examples", saved["examples"], "simple errors", saved["baseline_errors"])
    for group in ("language_errors", "family_errors"):
        errors = saved[group]
        print(group, sum(e[0] for e in errors.values()), errors)
