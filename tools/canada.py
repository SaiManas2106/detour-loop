"""Verify the Canadian first reading or replay the retained snapshots offline."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import re

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.operator_check import DATA, NINTH, extract, parity, summary

REPORT = DATA / "canada-first.json"
REPORT_SHA256 = "86cab537aac5fa51e2c68e8e98fa42e80c8f378dc60665aef7fc5e91e954420c"
INPUTS = ROOT / "artifacts/step8operator"
LOCKS = {
    "rows.json": "1002d8eab9a65ad2d5a93ccdf3136da7a5f49ce7c8cc33818204b1ea58b5b8ed",
    "blind.json": "6c75480235daf64a6e9f7b3a899dff09170d1c5aa273e3712d4e3701adf41a2e",
    "second.json": "67f149e5e66eb8b6358700c697fd87ff2dddeb8459d8fb085ae1f7b425dcfc92",
}
READERS = {
    "tools/ninth_language.json": "6dd5804f972fbe9e3bba4eec060c1cd5b930ec3c9d5b86bc30bd5adb805a8b61",
    "language.py": "ee2ac7a5fdc72b99573580c5cb8ec1671805cf8bd8be624c0b57c9f2b71bd759",
    "data/language.json": "7b7fb7a4feec4fcbefcacc2447f213cdb531e93e0d79ddce3b31dad6f09e4a52",
    "web/inspect.js": "dcc85ead3891cd03d623e9995cc1d2521d8d234c566e0ad86c25c4e6304b3022",
}


FROZEN = ROOT / "tools/eleventh_language.json"
if hashlib.sha256(FROZEN.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != READERS["data/language.json"]:
    raise ValueError("Check December 28 grammar snapshot")
RULES_11 = json.loads(FROZEN.read_bytes())
ELEVENTH = {k: re.compile(v, re.I) for k, v in RULES_11.items()}


def sources():
    # These interpreters understand optional inventory and route rules.
    # Replay with the original grammar, where those branches remain disabled.
    replay = {**READERS,
              "language.py": "d0dce4a9d32472dbb7e4d65bb0e62bff3483dc6fe4dccbb7ac2f661e10e4990b",
              "web/inspect.js": "3194d7b5a555802f9e181e600f8849b881ffcafae53f5b5f2f449680dde8f1ff"}
    for path, digest in replay.items():
        file = FROZEN if path == "data/language.json" else ROOT / path
        if hashlib.sha256(file.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != digest:
            raise ValueError(f"{path} differs from the first reading")
    snapshots = {}
    for name, digest in LOCKS.items():
        raw = (INPUTS / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"Changed snapshot {name}")
        snapshots[name] = json.loads(raw)
    rows = snapshots["rows.json"]
    stripped = [{k: row[k] for k in ("id", "agency", "station", "url", "text")} for row in rows]
    if stripped != snapshots["blind.json"]:
        raise ValueError("Second reading used different material")
    for row, second in zip(rows, snapshots["second.json"], strict=True):
        if row["id"] != second["id"] or sorted(row["expected"]) != sorted(second["expected"]):
            raise ValueError("Resolve labels before scoring")
    return rows


def score(rows):
    # Use public station names for error lists. Each appears once in this sample.
    return summary([dict(row, id=row["station"]) for row in rows])


def evaluate():
    groups = {"official": [], "indexed": []}
    samples = []
    for row in sources():
        text = row["text"]
        before, _ = extract(text, NINTH)
        current, spans = extract(text, ELEVENTH)
        samples.append([text, spans])
        group = "indexed" if row["agency"] == "OC Transpo (Otranspo indexed copy)" else "official"
        groups[group].append(dict(agency=row["agency"], station=row["station"], url=row["url"],
                                  sha256=hashlib.sha256(text.encode()).hexdigest(),
                                  expected=sorted(row["expected"]), baseline=before, revised=current))
    parity(samples, RULES_11)
    return dict(inputs_sha256=LOCKS, readers_sha256=READERS,
                groups={name: dict(summary=score(rows), details=rows) for name, rows in groups.items()})


def verify(report):
    if report["inputs_sha256"] != LOCKS or report["readers_sha256"] != READERS:
        raise ValueError("Changed input or reader commitments")
    groups = report["groups"]
    if set(groups) != {"official", "indexed"}:
        raise ValueError("Source groups changed")
    seen = set()
    for name, cases, positives in (("official", 7, 0), ("indexed", 2, 1)):
        rows = groups[name]["details"]
        totals = score(rows)
        if (totals != groups[name]["summary"] or totals["cases"] != cases
                or totals["positives"] != positives or totals["stations"] != cases):
            raise ValueError(f"Changed membership or scores for {name}")
        for row in rows:
            if row["sha256"] in seen or ("indexed copy" in row["agency"]) != (name == "indexed"):
                raise ValueError("Repeated or misclassified passage")
            seen.add(row["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", action="store_true", help="Replay original private files with Node.js")
    args = parser.parse_args()
    raw = REPORT.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != REPORT_SHA256:
        raise ValueError("First-pass report changed")
    saved = json.loads(raw)
    verify(saved)
    if args.inputs and evaluate() != saved:
        raise ValueError("Replay differs from the stored first reading")
    for name, group in saved["groups"].items():
        print(name, group["summary"]["metrics"]["revised"])
    print("Verified 7 official controls and 2 indexed excerpts" +
          (" with Python and browser replay." if args.inputs else " from stored predictions."))
