"""Reproduce the weights from the retained training set and authored contrasts."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import mention_model as mm


def rebuild():
    rows = mm.training()
    source = [[r["text"], r["expected"]] for r in rows]
    return dict(training_sha256=hashlib.sha256(json.dumps(source).encode()).hexdigest(),
                rows=len(rows), contrasts=len(list(mm.exercises())),
                threshold=mm.THRESHOLD, weights=mm.fit(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    saved = rebuild()
    if args.record:
        with mm.WEIGHTS.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(saved, out, indent=2)
            out.write("\n")
    if json.loads(mm.WEIGHTS.read_bytes()) != saved:
        raise ValueError("Training rows, threshold or fitted weights have changed")
    print(f"Reproduced {len(saved['weights'])} weights from {saved['rows']} examples")
