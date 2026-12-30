"""Check three outage controls separately from the numbered operator benchmark."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import operator_gate as gate, priority_check as p

LOCK = gate.DATA / "assistance-authorities.json"
OUTPUT = gate.DATA / "assistance-authorities-results.json"
VERSIONS = {"phase": p.reader.predict_phases, "current": p.reader.predict_rotation}
FILENAME = "authority-field-20261230.json"


def locked():
    cases = json.loads(LOCK.read_bytes())
    history = gate.History()
    patterns = set()
    for path in sorted(gate.DATA.glob("*.json")):
        if path in (LOCK, OUTPUT) or path.name.startswith('assistance-wayfinding-'):
            continue
        for item in gate.records(json.loads(path.read_bytes())):
            history.add(item)
            if isinstance(item.get("pattern"), str):
                patterns.add(item["pattern"])
    if [q["id"] for q in cases] != ["hatar", "gamlestaden", "taichung"]:
        raise ValueError("Check authority control cases")
    for row, check in zip(cases, gate.screen_batch(history, cases), strict=True):
        if (row["review"] != check["review"] or "repeated passage" in check["review"]
                or row["pattern"] in patterns or row["affected"] or row["expected"]
                or row["unnumbered"] != (row["id"] == "taichung")):
            raise ValueError("Check previous exposure or source role")
        patterns.add(row["pattern"])
    return cases


def replay(cases, folder):
    weights = p.reader.load()
    result = {}
    _, earlier = p.advice_check.previous(folder)
    seen = {p.template(t) for t in earlier}
    for row, (_, text) in zip(cases, p.check.captured(folder, FILENAME, cases), strict=True):
        if p.template(text) != row["pattern"] or row["pattern"] in seen:
            raise ValueError("Verify masked template")
        readings = {}
        for version, predict in VERSIONS.items():
            output = predict(text, weights)
            spans = output["description_spans"]
            if any(not (0 <= a < b <= len(text)) or not text[a:b].strip() for a, b in spans):
                raise ValueError("Invalid evidence for an unnumbered instruction")
            readings[version] = dict(passenger=sorted(set(output["model"])),
                                     affected=sorted({x["id"] for x in output["affected"]}),
                                     highlights=spans)
        result[row["id"]] = dict(digest=row["sha256"], readings=readings)
    return result


def verify(cases, packet):
    if set(packet) != {q["id"] for q in cases}:
        raise ValueError("Missing or unexpected output")
    for row in cases:
        item = packet[row["id"]]
        if item["digest"] != row["sha256"] or set(item["readings"]) != VERSIONS.keys():
            raise ValueError("Wrong source or endpoints")
        for version, out in item["readings"].items():
            print(row["id"], version, "extra recommendations", len(out["passenger"]),
                  "extra restrictions", len(out["affected"]),
                  "unnumbered highlight", bool(out["highlights"]), "expected", row["unnumbered"])
    print("Three controls. No numbered replacement, precision and recall unavailable.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    if args.record and not args.captures:
        cli.error("Use the original inputs to record results")
    cases = locked()
    if args.captures:
        observed = replay(cases, args.captures)
        if args.record:
            with OUTPUT.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(observed, out, indent=2)
                out.write("\n")
        if observed != json.loads(OUTPUT.read_bytes()):
            raise ValueError("Reader output changed. Keep the first measurements.")
    verify(cases, json.loads(OUTPUT.read_bytes()))
