"""Fit sparse field and passage features with the previous model as a fixed offset."""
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
import bulletin_reader as model


def examples():
    # Keep equipment codes and destinations identical between field roles.
    for title, device, destination in product(
            ["Équipement affecté", "Équipement impacté", "Appareil concerné", "Panne",
             "Travaux", "Maintenance", "Solution alternative", "Itinéraire de report"],
            ["Ascenseur R83", "Ascenseur n° 05", "Ascenseur K"],
            ["accès au hall", "vers la gare", "du quai sud", "près des bus"]):
        yield f"{title} : {device} {destination}", title.startswith(("Solution", "Itinéraire"))
    for title, device in product(["Affected equipment", "Outage", "Closure", "Service alternative",
                                  "Detour", "Equipment inspection"], ["Lift 16", "Elevator D", "Lift 062"]):
        yield f"{title}: {device} to the concourse", title in ("Detour", "Service alternative")
    for title, device in product(["Betroffener Aufzug", "Störung", "Wartung", "Alternative"],
                                 ["Aufzug AB 05", "Fahrstuhl 018", "Lift Nr. 12"]):
        yield f"{title}: {device} am Eingang", title == "Alternative"
    for name in ("5號電梯", "升降機09", "1号エレベーター"):
        for frame in ("無障礙通道改由{}進出", "乘客經由{}前往出口", "替代動線經由{}", "改由{}進站",
                      "可經{}進出", "請改由{}通行", "バリアフリー経路は{}経由"):
            yield frame.format(name), True
        for frame in ("{}故障", "不可使用{}", "無障礙通道的{}停用", "使用できない{}", "禁止使用{}",
                      "{}暫停使用", "無障礙{}故障", "暫停使用{}進出"):
            yield frame.format(name), False


def rebuild():
    rows = list(examples())
    original = model.base.load()
    obs = []
    for text, y in rows:
        item, = model.contextualize(text)
        feat = model.extra(text, item)
        if feat:
            obs.append((model.logit(item, original), tuple(sorted(feat)), y))
    weights = Counter()
    rng = random.Random(490)
    for _ in range(60):
        rng.shuffle(obs)
        for offset, terms, y in obs:
            error = y - model.base.prob(offset + sum(weights[t] for t in terms))
            for term in terms:
                weights[term] += .11 * (error - .002 * weights[term])
    if original.keys() & weights.keys():
        raise ValueError("Overlapping features")
    return dict(training_sha256=hashlib.sha256(json.dumps(rows).encode()).hexdigest(),
                examples=len(rows), observations=len(obs), threshold=model.THRESHOLD,
                weights={k: round(v, 8) for k, v in sorted(weights.items())})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    saved = rebuild()
    if args.record:
        with model.WEIGHTS.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(saved, out, indent=2)
            out.write("\n")
    if json.loads(model.WEIGHTS.read_bytes()) != saved:
        raise ValueError("Changed field training")
    print(f"Reproduced {len(saved['weights'])} field and passage weights from {saved['observations']} observations")
