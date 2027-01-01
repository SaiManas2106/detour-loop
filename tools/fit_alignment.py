"""Reproduce the fixed evidence fit. Rebuild features only with the original local snapshots."""
import argparse
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from aligned_evidence import Alignment, FEATURES, WEIGHTS, features, linear
from tools import complete_eval as last
from tools.complete_eval import require

TRAINING = ROOT / "data" / "alignment-fit.json"
older = (last.earlier.gap, last.earlier.single, last.earlier.coverage, last.earlier.policy,
         last.earlier.chain, last.earlier.form, last.earlier.first, last.earlier.second,
         last.sufficiency_eval, last.last)


def past(folder):
    for study in older:
        pages = json.loads(study.PANEL.read_bytes())
        key = json.loads(study.KEY.read_bytes())
        values = json.loads(study.RECORD.read_bytes())
        scores = values.get("primary", values)
        for site, b in pages["panel"].items():
            for i, (q, ts) in enumerate(study.restore(site, b, folder)):
                yield study.PANEL.stem, site, q, ts, scores[site][i], key["triples"][site][i], b["rows"][i]


def build(folder, readings):
    samples, index = [], set()
    for (group, site, q, texts, signals, labels, source), alignment in zip(past(folder), readings, strict=True):
        for j, (passage, label) in enumerate(zip(texts, labels, strict=True)):
            if label == "U":
                continue
            if label not in ("D","I"):
                raise ValueError("Invalid training label")
            key = (source["q"], source[("a", "rival", "another")[j]])
            if key in index:
                continue
            index.add(key)
            x = features(q, passage, signals["scores"][j], signals["margins"][j],
                         signals["checks"][j], alignment[j])
            samples.append([*x, int(label == "D")])
    return samples


def fit(rows):
    """Fixed L2-regularized logistic loss with an unpenalized intercept. No optional tuning step."""
    size = len(FEATURES)
    require(all(len(r) == size+1 and r[0] == 1 and r[-1] in (0, 1)
                and all(math.isfinite(x) and abs(x) <= 3 for x in r) for r in rows), "Bad feature matrix")
    weights = [0.0]*size
    # Solve the small positive definite Hessian system by elimination.
    for _ in range(20):
        matrix = [[0.0]*(size+1) for _ in weights]
        for j in range(1, size):
            matrix[j][j] = 9.0
            matrix[j][-1] = -9.0*weights[j]
        for row in rows:
            x, y = row[:-1], row[-1]
            p = 1/(1+math.exp(-linear(x, weights)))
            for j, v in enumerate(x):
                if not v:
                    continue
                h = v*p*(1-p)
                matrix[j][-1] += v*(y-p)
                for k, u in enumerate(x):
                    matrix[j][k] += h*u
        for j, row in enumerate(matrix):
            divisor = row[j]
            require(divisor > 0, "Degenerate training data")
            for k in range(j, size+1):
                row[k] /= divisor
            for i, other in enumerate(matrix):
                if i != j:
                    ratio = other[j]
                    for k in range(j, size+1):
                        other[k] -= ratio*row[k]
        delta = [r[-1] for r in matrix]
        weights = [w+d for w, d in zip(weights, delta)]
        if max(map(abs, delta)) < 1e-8:
            return tuple(round(w, 8) for w in weights)
    raise ValueError("Fit did not converge")


def reproduce(folder=None, models=None):
    rows = json.loads(TRAINING.read_bytes())
    require(len(rows) == 2425 and sum(r[-1] for r in rows) == 844, "Different evidence fit")
    if folder:
        encoder = Alignment(models)
        readings = [encoder.read(q, ts) for _, _, q, ts, *_ in past(folder)]
        require(rows == build(folder, readings), "Different training features")
    require(fit(rows) == WEIGHTS, "Different coefficients")
    print("Reproduced 18 coefficients from 2,425 earlier passage judgments")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path)
    parser.add_argument("--models", type=Path)
    args = parser.parse_args()
    if bool(args.local) != bool(args.models):
        parser.error("Use --local and --models together")
    reproduce(args.local, args.models)
