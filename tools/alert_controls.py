"""Recheck quantities and landmarks. These controls supply no positive passenger IDs."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import alert_search as source, numbered_validation as nv

RESULT = source.MANIFEST.with_name("alert-controls.json")
LOCK = "46a103b652910c991850ff54d5728dabfd32e40df3e2ed4afebe88e08cc443fc"
READING_DIGEST = "b4ada14af9742c769ecc6702a06d3c8be7bf7f485e82fc8db80d380d566f652d"
VERSIONS = nv.panel.operators.VERSIONS


def locked():
    raw = source.MANIFEST.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != LOCK:
        raise ValueError("Check input against e0d741a")
    data = json.loads(raw)
    if any(r["replacement"] or r["affected"] for r in data["cases"]):
        raise ValueError("Controls require empty ID references in both roles")
    return data


def replay(folder, manifest):
    original, texts = source.audit(folder)
    if original != manifest:
        raise ValueError("Different capture, screen or reference")
    weights = nv.field.p.reader.load()
    return {key: {version: nv.field.w.extract(text, reader(text, weights))
                  for version, reader in VERSIONS.items()} for key, text in texts.items()}


def covers(spans, landmark):
    """One continuous span must cover the whole named place in the input."""
    a, b = landmark
    return any(start <= a < b <= end for start, end in spans)


def recount(cases, results):
    if len(cases) != len(results) or {r["digest"] for r in cases} != results.keys():
        raise ValueError("Missing or repeated control")
    totals = {}
    for case in cases:
        readings = results[case["digest"]]
        if readings.keys() != VERSIONS.keys():
            raise ValueError("Need both versions")
        for version, reading in readings.items():
            group = totals.setdefault((case["family"], version), Counter())
            group.update(alerts=1, passenger=len(reading["passenger"]), affected=len(reading["affected"]))
            for channel in ("highlights", "places"):
                spans = reading[channel]
                group[channel] += int(bool(spans))
                if "landmark" in case:
                    group[channel + "_cover"] += int(covers(spans, case["landmark"]))
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--record", action="store_true", help="Save first readings once")
    args = parser.parse_args()
    if args.record and (not args.captures or RESULT.exists()):
        parser.error("Recording requires original captures and no existing readings")
    if nv.reader_digest() != nv.READER:
        raise ValueError("Check frozen reader")
    data = locked()
    if args.captures:
        result = replay(args.captures, data)
        if args.record:
            recount(data["cases"], result)
            with RESULT.open("x", encoding="utf-8", newline="\n") as out:
                out.write("{\n" + ",\n".join("  " + json.dumps(k) + ": " + json.dumps(v)
                                              for k, v in result.items()) + "\n}\n")
        if result != json.loads(RESULT.read_bytes()):
            raise ValueError("Original predictions changed")
    raw = RESULT.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != READING_DIGEST:
        raise ValueError("Check first readings against the recorded controls")
    totals = recount(data["cases"], json.loads(raw))
    print("Supplementary negative ID controls only", source.summary(data))
    for label, counts in sorted(totals.items()):
        print(*label, dict(counts))


if __name__ == "__main__":
    main()
