"""Learn bounded adjustments to a frozen notice model from fictional contrasts."""
import json
from pathlib import Path
import sys
import argparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bulletin_reader as old
import context_reader as reader
from mention_model import prob


def examples():
    for key in ("EL45", "EL74B", "EL 23", "EL982", "EL16", "EL054"):
        for frame in ("Use {} to take the outbound train.", "To transfer, take {}.",
                      "Please use {} at the gate.", "At the lobby: use {} to reach the bus.",
                      "Travel south to the next stop. The elevator ({}) is located at the plaza.",
                      "Exit the tram. Elevator access ({}) to the express is located on the corner.",
                      "Walk past the shops. The lift ({}) is located in the lobby."):
            yield frame.format(key), True
        for frame in ("The elevator {} (lobby to train) is unavailable.",
                      "Elevator {} (market to street) currently closed.",
                      "Lift {} (street level to taxi bay) out of service.",
                      "Use {} only when it reopens.", "Walk past the sign. Elevator {} is closed.",
                      "Take {} (hall to street) unavailable due to repairs.",
                      "Elevator {} is temporarily unavailable."):
            yield frame.format(key), False


def rebuild():
    weights = reader.prior.load()
    obs = []
    for text, expected in examples():
        for m in reader.contextualize(text):
            f = reader.features(text, m)
            previous = old.logit(m, weights) + sum(weights.get(k, 0.) * v for k, v in f.items())
            obs.append((previous, [k for k in f if k.startswith("context:")], expected))
    offsets = {k:0. for k in ("context:down", "context:ride", "context:waypoint")}
    for _ in range(160):
        gradients = {k:0. for k in offsets}
        for previous, names, expected in obs:
            err = float(expected) - prob(previous + sum(offsets[k] for k in names))
            for k in names:
                gradients[k] += err
        for k in offsets:
            offsets[k] += 0.06*(gradients[k] - 0.15*offsets[k])
    return dict(threshold=reader.THRESHOLD, examples=len(list(examples())), observations=len(obs),
                weights={k:round(v,8) for k,v in offsets.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    saved = rebuild()
    if args.record:
        with reader.WEIGHTS.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(saved, f, indent=2)
            f.write("\n")
    if json.loads(reader.WEIGHTS.read_bytes()) != saved:
        raise ValueError("Check fitted context weights")
    print("Reproduced", saved["observations"], "fictional mention decisions.", saved["weights"])
