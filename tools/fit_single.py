"""Reproduce the passage fit. With --local, also rebuild every feature from archived questions."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.wording_panel import earlier, require
from tools import fit_passages
from single_passage import COLUMNS, vector, linear, features

DATA = ROOT / "data" / "single-fit.json"


def examples(folder):
    source = json.loads(fit_passages.DATA.read_bytes())["rows"]
    rows = []
    for tag, q, texts, scores, labels in earlier(folder)[2]:
        if tag == "fiction":
            continue
        for t, raw, label in zip(texts, scores, labels, strict=True):
            if label == "U":
                continue
            base = source[len(rows)]
            require(base[:3] == features(raw, 0)[:3] and base[-1] == int(label == "D"), "Source changed")
            rows.append([*vector(q, t, base[:-1]), base[-1]])
    require(len(rows) == len(source) == 2771, "Incomplete fit")
    return rows


def fit(rows):
    """Fixed L2-regularized logistic loss with an unpenalized intercept. No optional tuning step."""
    size = len(COLUMNS)
    require(all(len(r) == size+1 and r[0] == 1 and r[-1] in (0, 1)
                and all(math.isfinite(x) and abs(x) <= 3 for x in r) for r in rows), "Bad feature matrix")
    weights = [0.0]*size
    # Solve the small positive definite Hessian system by elimination.
    for _ in range(20):
        matrix = [[0.0]*(size+1) for _ in weights]
        for j in range(1, size):
            matrix[j][j] = 4.0
            matrix[j][-1] = -4.0*weights[j]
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


def main():
    from single_passage import WEIGHTS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path)
    args = parser.parse_args()
    raw = DATA.read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == "8035949c5a554c10de7890f4b0fc6509f7f59e7fac608f5b1597b6c9e1a8dad2",
            "Changed fit data")
    obj = json.loads(raw)
    require(obj["columns"] == [*COLUMNS, "sufficient"], "Feature order changed")
    if args.local:
        require(obj["rows"] == examples(args.local), "Historical features changed")
    require(fit(obj["rows"]) == WEIGHTS, "Fit changed")
    print("Reproduced", len(WEIGHTS), "coefficients on", len(obj["rows"]), "historical passages")


if __name__ == "__main__":
    main()
