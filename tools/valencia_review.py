"""Reproduce the first Metrovalencia board reading on both frozen versions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import scope_review as scope

field = scope.field
LABELS = scope.LABELS.with_name("valencia-labels.json")
RESULTS = LABELS.with_name("valencia-readings.json")
FILENAME = "valencia-20261230.json"
LOCK = "307e4297386dbd79c3060c052f1aaa8ceb9e640316579576d597ac6edb0f00a3"


def locked():
    if sha256(LABELS.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != LOCK:
        raise ValueError("Check references against 9cb9617")
    cases = field.w.screen(LABELS, (), unique_issuers=False)
    history, patterns = field.gate.History(), set()
    for batch in (scope.frozen, scope.cabins, scope.street, scope):
        for ref in json.loads(batch.LABELS.read_bytes()):
            history.add(ref)
            patterns.add(ref["pattern"])
    for row in cases:
        if history.screen(row)["review"] or row["pattern"] in patterns or field.group(row) != "new operators":
            raise ValueError("Check operator or wording overlap")
        patterns.add(row["pattern"])
    return cases


def replay(cases, folder):
    history = scope.prior(folder)
    history.update(text for _, text in field.p.check.captured(folder, scope.FILENAME, scope.locked()))
    whole = (folder / "genoawhole-20261230.txt").read_text(encoding="utf-8")
    history.add(whole)
    if field.p.audit.digest(whole) != scope.FULL or len(history) != 1606:
        raise ValueError("Check prior source archive")
    inputs = list(field.p.check.captured(folder, FILENAME, cases))
    return scope.street.replay(cases, inputs, history)


def verify(cases, packet):
    if list(packet) != [row["id"] for row in cases]:
        raise ValueError("Missing or reordered station")
    for row in cases:
        scope.check_item(packet[row["id"]], row["sha256"])
    return packet


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    cases = locked()
    if args.record and not args.captures:
        cli.error("Supply private sources")
    if args.captures:
        observed = verify(cases, replay(cases, args.captures))
        if args.record:
            with RESULTS.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(observed, f, indent=2)
                f.write("\n")
        if observed != json.loads(RESULTS.read_bytes()):
            raise ValueError("Archived readings changed")
    for key, item in verify(cases, json.loads(RESULTS.read_bytes())).items():
        print(key, {v: (r["passenger"], r["affected"]) for v, r in item["readings"].items()})
