"""Train the structured reader with invented fields and role contrasts."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import structured_reader as sr
import mention_model as mm


def fields():
    # The parser flattens header and cell at prediction time. Use generic
    # stand-ins during training. No feature uses the target identity.
    for name in ("17", "Q2", "07", "E", "B91"):
        for frame in (
                "Alternative lift: {} is working as normal.",
                "Alternate access: Stair D and {}.", "Other options: {}.",
                "Alternate locations: East wing {}.", "Alternative equipment: {}.",
                "Alternative access: {} during the interruption.",
                "Alternative: {} in corridor 2 remains open throughout the work.",
                "{} near the center of the station can be used until service returns.",
                "{} located across from the gate is available and can be used during repairs.",
                "{} behind the café is operating and can be used for access.",
                "Passengers can use {} instead.", "Use the freight {} for passenger access.",
                "Take {} to the side entrance.", "Please use the passenger {}.",
                "Please use {} which is near the security office."):
            yield dict(text=frame.format("elevator " + name), expected=[name])
        for frame in (
                "Location: {} in the lobby.", "Location: {} (west lift).",
                "Location: {} (main passenger lift).", "Affected equipment: {}.",
                "Out of order: {}.", "Elevator location: East wing {}.",
                "Description: {} main entrance.", "Current status: {} in normal service.",
                "Maintenance: {} will be closed.", "Duration: {} through Friday.",
                "Please use {} only for cargo.", "Use {} for freight service.",
                "Please use {} for freight only.", "Use {} for staff only.",
                "Please use {} (freight) for deliveries only.", "Use {} for goods only.",
                "Use {} for service personnel only.", "Use {} for authorized employees only."):
            yield dict(text=frame.format("elevator " + name), expected=[])


def rebuild():
    rows = mm.training() + list(fields())
    source = [[r["text"], r["expected"]] for r in rows]
    return dict(training_sha256=hashlib.sha256(json.dumps(source).encode()).hexdigest(),
                rows=len(rows), additional=len(list(fields())),
                threshold=mm.THRESHOLD, weights=mm.fit(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    saved = rebuild()
    if args.record:
        with sr.WEIGHTS.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(saved, out, indent=2)
            out.write("\n")
    if json.loads(sr.WEIGHTS.read_bytes()) != saved:
        raise ValueError("Check structured reader training")
    print(f"Reproduced {len(saved['weights'])} weights from {saved['rows']} examples")
