"""Rebuild the standalone role classifier from versioned, previously seen examples."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import lift_classifier as learner
from tools.language_eval import metrics


def training():
    rows = learner.training_rows()
    model = learner.train(rows)
    files = [ROOT / "data" / (name + ".json") for name in (*learner.TRAIN, "language")]
    sources = {p.name: hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in files}
    training = [dict(id=str(row["id"]), expected=[learner.canonical(c) for c in row["expected"]],
                     model=learner.predict(row["text"], model)["model"]) for row in rows]
    return dict(threshold=learner.THRESHOLD, inputs=sources, training_rows=len(rows),
                unique_texts=len({r["text"] for r in rows}), fitted_metrics=metrics(training, "model"),
                weights=model)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    saved = training()
    if args.record:
        with learner.WEIGHTS.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(saved, f, indent=2)
            f.write("\n")
    if json.loads(learner.WEIGHTS.read_bytes()) != saved:
        raise ValueError("Saved model differs from the training run")
    print("Rebuilt", len(saved["weights"]), "weights on", saved["training_rows"], "training passages")
