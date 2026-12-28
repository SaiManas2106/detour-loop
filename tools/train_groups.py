"""Add new authored contrasts for work schedules, outage management and directions."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.train_structured import fields
import group_reader as reader
import mention_model as mm


def schedules():
    for name in ("R7", "12", "A", "B4", "24", "05"):
        for frame in (
                "The inspection begins with {}.", "We will start on Monday with {}.",
                "The process is expected to begin with {} and proceed in sequence.",
                "They will proceed in order starting with {}.", "We start with {} then move to the next.",
                "Work on the passenger bank begins with {}.", "Work will proceed to {}.",
                "Technicians will proceed with {} in order.",
                "Each team will manage use of {} and visitors should go to another entrance.",
                "During this time staff will coordinate use of {}.", "We regulate use of {}.",
                "We manage the use of {} for this event.",
                "Our staff can help to manage use of {} efficiently and we request everyone use the stairs.",
                "We will manage use of {} but for access please follow signs to the other lifts.",
                "To help us plan for deliveries, {} will be tested today.",
                "So we can accommodate use, {} and the others are planned for inspection on Friday.",
                "We can plan access during work as {} is scheduled for a later day.",
                "While customers can use the stairs, {} is planned for testing tomorrow.",
                "Facility staff will oversee the use of {} as the day continues.",
                "To help plan for service, {} is scheduled for Friday.",
                "To coordinate use, {} is planned for testing next week.",
                "The shutdown of {} is planned for Saturday.", "The repairs affect {}.",
                "The order will be {} then the others.", "Affected area: lobby at {} on this floor.",
                "{} would not serve the upper concourse during work.", "{} will not serve this station.",
                "Repairs to {} are in progress.", "We are waiting for {} to be fixed.",
                "We expect to restore {} soon.", "Staff will assist with the operation of {}."):
            yield dict(text=frame.format("elevator " + name), expected=[])
        for frame in (
                "Travelers should proceed to {}.", "To use the station, take {}.",
                "Use {} while the team works.", "For assistance, please use {}.",
                "Please use the passenger {}.", "Go to {} to access this floor.",
                "Take {} then go to the stairs.", "You can make use of {}.",
                "Passengers will need to use {} in the meantime.",
                "Travelers will have to use {} for the north entrance.",
                "Passengers with mobility issues may use {}.",
                "Please follow the diversion to {} and take it to the street.",
                "Please leave the station using {}.", "Access the platform by {}.",
                "Visitors should use {} for the garage.", "Please use {} instead.",
                "Please use {} or the stairs.", "Access via {} at the west entrance.",
                "Passengers can use {} to reach the concourse during this work.",
                "The alternate route starts with {}.", "Please proceed to use {}."):
            yield dict(text=frame.format("elevator " + name), expected=[name])


def rebuild():
    rows = mm.training() + list(fields()) + list(schedules())
    source = [[r["text"], r["expected"]] for r in rows]
    return dict(training_sha256=hashlib.sha256(json.dumps(source).encode()).hexdigest(),
                rows=len(rows), additional=len(list(schedules())),
                threshold=mm.THRESHOLD, weights=mm.fit(rows))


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
        raise ValueError("Check model training and threshold")
    print(f"Reproduced {len(saved['weights'])} weights from {saved['rows']} examples")
