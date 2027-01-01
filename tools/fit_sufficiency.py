"""Refit the small verifier and replay development batches with each entire batch held out."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import fact_audit as earlier, fit_single
from tools.wording_panel import require
from answer_form import evaluate
from passage_support import Decision
from sufficiency import COLUMNS, WEIGHTS, inputs, assess, apply

DATA = ROOT / "data" / "sufficiency-fit.json"
STUDIES = (earlier.coverage, earlier.policy, earlier.chain, earlier.form, earlier.first, earlier.second)
BASE = earlier.coverage


def create(folder):
    """No site, rank, presentation or withdrawal flags in the features."""
    batches = {}
    for study in STUDIES:
        pages = json.loads(study.PANEL.read_bytes())
        key = json.loads(study.KEY.read_bytes())
        saved = json.loads(study.RECORD.read_bytes())
        name = study.PANEL.name.split("-")[0]
        rows = batches[name] = []
        for site, batch in pages["panel"].items():
            data = saved.get("primary", saved)[site]
            source = study.restore(site, batch, folder)
            for i, ((q, texts), row) in enumerate(zip(source, data, strict=True), 1):
                labels = list(key["triples"][site][i-1])
                for n, index, col, change in earlier.CORRECTIONS.get(name, []):
                    if (site, i) == (n, index):
                        require(labels[col-1] == "I", "Original labels changed")
                        labels[col-1] = change
                x = [inputs(q, t, *(row[f][j] for f in BASE.FIELDS)) for j, t in enumerate(texts)]
                refs = {}
                for c, ids in BASE.CONTEXTS.items():
                    keys = BASE.mapping(ids)
                    old = evaluate(q, {k: texts[j] for k, j in keys.items()}, *BASE.select_values(row, keys))
                    refs[c] = [old.status, keys.get(old.line)]
                indirect = [j-1 for k, j in key["indirect"][site] if k == i]
                rows.append([x, "".join(labels), indirect, refs])
    return {"columns": COLUMNS, "batches": batches}


def training(batches, exclude=None):
    rows = [v+[int(label == "D")] for name, group in batches.items() if name != exclude
            for x, labels, _, _ in group for v, label in zip(x, labels, strict=True) if label != "U"]
    # Reuse the same 18-dimensional Newton solver and L2 penalty. No old coefficients.
    require(len(COLUMNS) == len(fit_single.COLUMNS), "Unexpected solver dimension")
    return fit_single.fit(rows), len(rows)


def replay(batches, folded):
    counts = Counter()
    for name, group in batches.items():
        w = training(batches, name)[0] if folded else WEIGHTS
        for x, labels, implied, refs in group:
            for c, ids in BASE.CONTEXTS.items():
                status, j = refs[c]
                before = Decision(status, j)
                after = apply(before, {k: assess(x[k], w) for k in ids})
                if j is not None and after.line is None:
                    counts["removed "+labels[j]] += 1
                    counts["lost indirect"] += int(j in implied)
                if after.status == "ask" and status != "ask":
                    empty = all(labels[k] == "I" for k in ids)
                    counts["new valid request" if empty else "new unconfirmed request"] += 1
    return dict(counts)


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path)
    args = parser.parse_args()
    earlier.first.main.pinned({"data/sufficiency-fit.json": "0e14cd4e070a0d43bfda1873f9f9dec21629759c042f26f021b409c20760a67a"})
    data = json.loads(DATA.read_bytes())
    require(data["columns"] == list(COLUMNS), "Column mismatch")
    if args.local:
        require(json.loads(json.dumps(create(args.local))) == data, "Development features changed")
    batches = data["batches"]
    w, n = training(batches)
    require(w == WEIGHTS, "Fit changed")
    print("Reproduced", n, "labeled development passages over", len(batches), "batches")
    print("All development data", replay(batches, False))
    print("Held out by batch", replay(batches, True))


if __name__ == "__main__":
    run()
