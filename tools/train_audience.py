"""Fit and evaluate a small categorical tree on the original fictional material."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import audience_tree as actor
import audience_role
from tools.train_clauses import fit as fit_weights
from tools.clause_novelty import cm, disjoint, samples, vector


def train(rows):
    # Every question is a binary semantic cue. Tie breaks are lexical and stable.
    def grow(examples, remaining):
        counts = Counter(y for _, y in examples)
        total = len(examples)
        leaf = {"counts": dict(sorted(counts.items()))}
        if len(counts) == 1 or not remaining:
            return leaf
        best = sum(n*n for n in counts.values()) / total
        chosen = None
        for key in remaining:
            yes = Counter(y for v, y in examples if key in v)
            size = sum(yes.values())
            if min(size, total - size) < 2:
                continue
            gain = sum(n*n for n in yes.values()) / size
            gain += sum(n*n for n in (counts - yes).values()) / (total - size)
            if gain > best + 1e-10:
                best, chosen = gain, key
        if not chosen:
            return leaf
        rest = [k for k in remaining if k != chosen]
        return dict(cue=chosen,
                    yes=grow([(v, y) for v, y in examples if chosen in v], rest),
                    no=grow([(v, y) for v, y in examples if chosen not in v], rest))

    return grow([(vector(r), r[-1]) for r in rows], sorted(cm.CUES))


def score(rows, family):
    result = {}
    for _, fit, held in disjoint(rows, family=family):
        tree = train(fit)
        weights = fit_weights(fit)
        for row in held:
            keys, truth = vector(row), row[-1]
            for label, guess in (("tree", actor.classify(keys, tree)), ("rules", actor.rules(keys)),
                                 ("previous", cm.classify(keys, weights)),
                                 ("guarded", audience_role.select(keys, weights))):
                tally = result.setdefault(label, Counter())
                tally["n"] += 1
                tally["errors"] += guess != truth
                tally["correct_ride"] += guess == truth == "ride"
                tally["extra_ride"] += guess == "ride" and truth != "ride"
                tally["staff_to_ride"] += guess == "ride" and truth == "staff"
                tally["missed_ride"] += guess != "ride" and truth == "ride"
    return result


def rebuild():
    rows = list(samples())
    return dict(features=sorted(cm.CUES), roles=list(cm.CLASSES), tree=train(rows),
                vector=score(rows, False), family_and_vector=score(rows, True))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    saved = rebuild()
    report = actor.PATH.with_name("audience-scores.json")
    controls = {test: {name: saved[test].pop(name) for name in ("previous", "guarded")}
                for test in ("vector", "family_and_vector")}
    if args.record:
        with report.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(controls, out, indent=2)
            out.write("\n")
    if json.loads(actor.PATH.read_bytes()) != saved or json.loads(report.read_bytes()) != controls:
        raise ValueError("Audience model or fold results changed")
    for test in ("vector", "family_and_vector"):
        print(test, controls[test], saved[test])
