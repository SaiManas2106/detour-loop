"""Recount first readings on the locked operator sample. Raw passages stay local."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import lamp_audit as lamp, relation_field as field

LABELS = lamp.LABELS.with_name("frozen-operators.json")
RESULTS = LABELS.with_name("frozen-readings.json")
FILENAME = "frozen-sources-20261230.json"
LOCK = "c2d6bbbf3ca229088d59bd1ee8e3a3ddd63ada7dc8e0e4ad97529a98f1b556e1"
VERSIONS = {"before": field.p.reader.predict_closures, "current": field.p.reader.predict}


def locked():
    if hashlib.sha256(LABELS.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != LOCK:
        raise ValueError("Check references against 989689e")
    return field.w.screen(LABELS, (), unique_issuers=True)


def prior(folder):
    archive = set(field.study.archive(folder).values())
    archive.update(t for _, t in field.p.check.captured(folder, field.FILENAME, field.locked()))
    for r, label in zip(json.loads((folder / "lamp-wording.json").read_bytes()),
                        json.loads(lamp.LABELS.read_bytes()), strict=True):
        if r["id"] != label["id"] or field.p.audit.digest(r["text"]) != label["digest"]:
            raise ValueError("Inconsistent historical source")
        archive.add(r["text"])
    if len(archive) != 1570:
        raise ValueError("Incomplete history")
    return archive


def replay(cases, folder):
    history = prior(folder)
    fresh = list(field.p.check.captured(folder, FILENAME, cases))
    if field.w.overlap(fresh, history):
        raise ValueError("Overlapping passage")
    return field.w.analyze(cases, VERSIONS, history, fresh)


def primary(cases, packet):
    eligible = [r for r in cases if field.group(r) == "new operators"]
    if {r["id"] for r in eligible} != {"chafford", "denhaag"}:
        raise ValueError("New operator cohort changed")
    pairs = []
    for r in eligible:
        out = packet[r["id"]]["readings"]
        pairs.append([[r["expected"], r["affected"]]] +
                     [[out[k]["passenger"], out[k]["affected"]] for k in VERSIONS])
    return field.study.statistics(pairs)["passenger"]


def verify(cases, packet):
    field.verify(cases, packet)
    stats = primary(cases, packet)
    print("New operator decision:", field.decision(stats))
    return stats


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true", help="Only for the initial reading")
    args = cli.parse_args()
    if args.record and not args.captures:
        cli.error("Supply original passages")
    cases = locked()
    if args.captures:
        readings = replay(cases, args.captures)
        if args.record:
            with RESULTS.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(readings, f, indent=2)
                f.write("\n")
        if readings != json.loads(RESULTS.read_bytes()):
            raise ValueError("First readings changed")
    verify(cases, json.loads(RESULTS.read_bytes()))
