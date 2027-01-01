"""Reproduce the local passage fit with the standard library. The source archive is optional."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from passage_support import FEATURES, features, linear
from tools.wording_panel import earlier, require

DATA = ROOT / "data" / "support-fit.json"


def examples(folder, models=None, cached=None):
    """The historical mix excludes fictional, ambiguous and subsequent development examples."""
    records = earlier(folder)[2]
    if models:
        from answerability import Reader
        reader = Reader(models)
    rows, seen, questions = [], set(), set()
    for n, (tag, q, texts, scores, labels) in enumerate(records):
        if tag == "fiction":
            continue
        questions.add(q)
        for i, (t, raw, label) in enumerate(zip(texts, scores, labels, strict=True)):
            if label == "U":
                continue
            require(label in "DI" and (q, t) not in seen, "Unexpected training passage")
            seen.add((q, t))
            span = reader(q, t) if models else cached[n][i]
            rows.append([*features(raw, span), int(label == "D")])
    require(len(questions) == 1136 and len(rows) == 2771 and sum(r[-1] for r in rows) == 1184,
            "Historical set changed")
    return rows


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
    from passage_support import WEIGHTS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, help="Archived question history for optional feature reconstruction")
    parser.add_argument("--models", type=Path, help="Directory holding the local answer reader")
    args = parser.parse_args()
    require(bool(args.local) == bool(args.models), "Supply both archives and local models")
    raw = DATA.read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == "67527f42f5753aa4cb20cfea3d9e3a7cd827c90e8772f6b394f075570c00f8ca", "Changed fitting records")
    obj = json.loads(raw)
    require(tuple(obj["columns"]) == (*FEATURES, "sufficient"), "Feature order changed")
    rows = obj["rows"]
    if args.local:
        require(examples(args.local, models=args.models) == rows, "Changed feature reconstruction")
    weights = fit(rows)
    require(weights == WEIGHTS, "Support fit changed")
    print("Reproduced all four fitted weights from", len(rows), "historical passages.")


if __name__ == "__main__":
    main()
