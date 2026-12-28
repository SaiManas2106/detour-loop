"""Train role and status features on authored contrasts, with no external packages."""
import argparse
from collections import Counter
import hashlib
from itertools import product
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.train_groups import schedules, fields
import layout_reader as reader
import mention_model as mm


def exercises():
    for name in ("R7", "12", "A", "B4", "24", "05"):
        for frame in (
                "Options for access: {} in the entrance hall.",
                "Alternative routes: {} in the central building.",
                "Please use the alternatives listed below: {}.",
                "Alternative routes include {} on the north side.",
                "Please take the following lifts: {}."):
            yield dict(text=frame.format("lift " + name), expected=[name])
        for frame in (
                "(c) {}: Elevator replacement work begins in April.",
                "(d) {}: Renovation work will take place on Wednesday.",
                "Work schedule: {} is unavailable.", "Affected lifts: {} in the office.",
                "{} next to the library remains open during construction.",
                "{} adjacent to the lobby will stay open at this time.",
                "Suspension of lift service for {} at the entrance.",
                "Service of {} at the lower floor will be suspended during maintenance.",
                "Closures: {} by the park.", "Building access: {} opens on Monday.",
                "Maintenance schedule: {} is shut.", "Closed until Friday: {}."):
            yield dict(text=frame.format("lift " + name), expected=[])


def tables():
    up = ("working", "operational", "in service", "good service", "open")
    down = ("not working", "out of service", "unavailable", "closed")
    prompts = ("Please use the alternatives.", "Consider other options.",
               "Alternate routes", "Maintenance status", "Information", "Service report")
    # Positive and negative target states appear with the same names,
    # locations, states of neighboring equipment and direction headings.
    for i, (prompt, own, peer) in enumerate(product(prompts, up + down, up + down + ("",))):
        target = "Lift East QZ 014 " + own
        other = "Lift 812 HS " + peer
        units = [target, other] if i % 2 else [other, target]
        cell = " Or ".join(units) if peer else target
        text = f"North Station\n{prompt}\nJourney\tEquipment\nExit to platform\t{cell}"
        label = []
        if prompt in prompts[:3]:
            if own in up and peer in down:
                label.append("QZ014")
            if peer in up and own in down:
                label.append("812 HS")
        yield dict(text=text, expected=label)


def fit_cells(rows):
    samples = []
    for row in rows:
        for _, _, group in reader.cells(row["text"]):
            for m in group:
                samples.append((int(m.codes[0][0] in row["expected"]), tuple(sorted(reader.features(m)))))
    weights = Counter()
    rng = random.Random(490)
    for epoch in range(40):
        rng.shuffle(samples)
        for label, keys in samples:
            error = label - mm.prob(sum(weights[k] for k in keys))
            for k in keys:
                weights[k] += .12 * (error - .002 * weights[k])
    return {k: round(v, 8) for k, v in sorted(weights.items())}


def rebuild():
    rows = mm.training() + list(fields()) + list(schedules()) + list(exercises())
    cell_rows = list(tables())
    weights = mm.fit(rows)
    coefficients = fit_cells(cell_rows)
    if weights.keys() & coefficients.keys():
        raise ValueError("Check feature names")
    source = [[r["text"], r["expected"]] for r in rows + cell_rows]
    return dict(training_sha256=hashlib.sha256(json.dumps(source).encode()).hexdigest(),
                prose=len(rows), tables=len(cell_rows), threshold=mm.THRESHOLD,
                weights={**weights, **coefficients})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    saved = rebuild()
    if args.record:
        with reader.WEIGHTS.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(saved, out, indent=2)
            out.write("\n")
    if json.loads(reader.WEIGHTS.read_bytes()) != saved:
        raise ValueError("Training data or fitted weights have changed")
    print(f"Reproduced {len(saved['weights'])} weights from {saved['prose']} prose and {saved['tables']} tables")
