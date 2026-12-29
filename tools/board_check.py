"""Replay a held-out Danish board. Each entry is separate, never a cross-station match."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import assistance_review as reader
from tools import operator_gate, prose_audit


def manifest():
    history, _ = prose_audit.audit()
    for name in ("assistance-sources", "assistance-transfer"):
        operator_gate.screen_batch(history, prose_audit.read(name))
    rows = prose_audit.read("assistance-dsb")
    grades = operator_gate.screen_batch(history, rows)
    if len(rows) != 12 or any(r["review"] or r["positive"] for r in grades):
        raise ValueError("Check prior exposure or changed DSB selection")
    return rows


def replay(folder, rows, predict):
    original = json.loads((folder / "dsb29.json").read_bytes())
    weights = reader.load()
    details = []
    for row, text in zip(rows, original, strict=True):
        if (prose_audit.digest(text) != row["sha256"] or
                prose_audit.role_audit.fingerprint(dict(text=text)) != row["normalized"]):
            raise ValueError("Check DSB source " + row["id"])
        result = predict(text, weights)
        for hit in result["affected"]:
            a, b = hit["span"]
            if text[a:b].upper() != hit["id"]:
                raise ValueError("Invalid source offset")
        probes = []
        for key in row["affected"]:
            outcome = reader.compare(result, [key])
            probes.append(dict(key=key, status=outcome["status"],
                               warned=outcome["hold"] and key in outcome["affected"]))
        details.append(dict(id=row["id"], recommended=result["model"],
                            affected=result["affected"], probes=probes))
    return details


def score(rows, details):
    expected = set()
    observed = set()
    suggested = warned = 0
    for label, item in zip(rows, details, strict=True):
        key = label["id"]
        if item["id"] != key or [r["key"] for r in item["probes"]] != label["affected"]:
            raise ValueError("Check paired DSB records")
        expected.update((key, code) for code in label["affected"])
        observed.update((key, hit["id"]) for hit in item["affected"])
        suggested += len(item["recommended"])
        warned += sum(bool(r["warned"]) for r in item["probes"])
    return dict(entries=len(rows), recommended=suggested, expected_down=len(expected),
                found_down=len(expected & observed), extra_down=len(observed - expected),
                explicit_warnings=warned)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    args = parser.parse_args()
    rows = manifest()
    details = prose_audit.read("assistance-dsb-first")
    if args.captures and replay(args.captures, rows, reader.predict) != details:
        raise ValueError("DSB result changed")
    print("DSB", score(rows, details))


if __name__ == "__main__":
    main()
