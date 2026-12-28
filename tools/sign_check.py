"""Replay the synthetic sign challenge and verify the current browser's evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.operator_check import NINTH, RX, DATA, extract, parity, summary

TENTH = {k: re.compile(v, re.I) for k, v in json.loads(
    (ROOT / "tools/tenth_language.json").read_bytes()).items()}
LOCK = "e52d1c068d0d19a5b4bae3a2bef61480b59d6cc3dfcf6b1b707469270b486450"


def calculate(grammar):
    raw = (DATA / "sign-tests.json").read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != LOCK:
        raise ValueError("Sign test changed")
    rows, samples = [], []
    for case in json.loads(raw):
        text = case["text"]
        before, _ = extract(text, NINTH)
        after, evidence = extract(text, grammar)
        samples.append([text, evidence])
        rows.append(dict(id=case["id"], station="synthetic", expected=sorted(case["expected"]),
                         baseline=before, revised=after))
    if len(set(r["id"] for r in rows)) != 32 or sum(bool(r["expected"]) for r in rows) != 16:
        raise ValueError("Wrong composition")
    if grammar is RX and shutil.which("node"):
        parity(samples)
    report = summary(rows)
    del report["stations"], report["positive_stations"]
    return dict(summary=report, details=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", action="store_true")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    result = calculate(RX if args.current else TENTH)
    path = DATA / ("sign-retest.json" if args.current else "sign-first.json")
    if args.record:
        with path.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(result, f, indent=2)
            f.write("\n")
    if result != json.loads(path.read_bytes()):
        raise ValueError("Changed sign challenge results")
    print(result["summary"])
