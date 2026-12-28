"""Verify independent operator results without redistributing the source texts."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from language import RX, references, canonical
from tools.cross_agency import summary

DATA = ROOT / "data"
NINTH = {k: re.compile(v, re.I) for k, v in json.loads(
    (ROOT / "tools/ninth_language.json").read_bytes()).items()}
LOCKS = {
    "agencyA": "363e44e1e3364940cbe051110e63a39b737d7107a5911889b1b58a6c8ecd6b19",
    "agencyB": "47ec8d3be17e5b2b49acee9d51e4383b19154d851027b417d96909f53286696e",
    "perth": "9d23f2db0e8092f26e5b15e8061031e90125f7807236496b2f95fc81c00edd7b",
}


def source(group):
    folder = ROOT / "artifacts" / ("dec28-" + group)
    raw = (folder / "rows.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != LOCKS[group]:
        raise ValueError("Source commitment changed")
    rows = json.loads(raw)
    if group != "perth":
        second = json.loads((folder / "second.json").read_bytes())
        if {r["id"]: sorted(r["expected"]) for r in rows} != second:
            raise ValueError("Resolve labels before scoring")
    return rows


def slice_name(group, key):
    if group == "agencyA":
        return "MARTA wayfinding" if key.startswith("atl-2024") else "MARTA outages"
    if group == "agencyB":
        return "TfL outages" if key <= "tfl-07" else "TfL guide and information requests"
    return "Perth development passages"


def parity(samples, grammar=None):
    script = r"""
    const fs = require('node:fs'), assert = require('node:assert/strict');
    const [grammar, samples] = JSON.parse(fs.readFileSync(0,'utf-8'));
    if (grammar) globalThis.DetourRules = grammar;
    require('./web/inspect.js');
    for (const [text, expected] of samples) {
      const actual = [...globalThis.DetourAudit.references(text,'')].map(r =>
        [r.to, text.slice(r.offset, r.offset+r.length), Array.from(text.slice(0,r.offset)).length]);
      assert.deepEqual(actual, expected);
    }"""
    subprocess.run(["node", "-e", script], cwd=ROOT, input=json.dumps([grammar, samples]).encode(), check=True)


def extract(text, grammar):
    evidence = []
    for r in references(text, "", False, grammar):
        i = r["offset"]
        raw = text[i:i+r["length"]]
        if canonical(raw) != r["to"]:
            raise ValueError("Source span mismatch")
        evidence.append([r["to"], raw, i])
    return sorted({row[0] for row in evidence}), evidence


def evaluate(current=False):
    batches, samples = {}, []
    for group in LOCKS:
        for record in source(group):
            text, key = record["text"], record["id"]
            original, spans = extract(text, NINTH)
            tested, spans = extract(text, RX if current else NINTH)
            samples.append([text, spans])
            rows = batches.setdefault(slice_name(group, key), [])
            rows.append(dict(id=key, station=record["station"], url=record["url"],
                             sha256=hashlib.sha256(text.encode()).hexdigest(),
                             expected=sorted(record["expected"]), baseline=original, revised=tested))
    if current:
        parity(samples)
    return {name: dict(summary=summary(rows), details=rows) for name, rows in batches.items()}


def verify(report):
    seen, keys = set(), set()
    for name, batch in report.items():
        rows = batch["details"]
        if summary(rows) != batch["summary"]:
            raise ValueError("Changed metrics for " + name)
        for row in rows:
            if row["sha256"] in seen or row["id"] in keys:
                raise ValueError("Duplicate record")
            seen.add(row["sha256"])
            keys.add(row["id"])
    if len(seen) != 24:
        raise ValueError("Incomplete operator study")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", action="store_true")
    parser.add_argument("--inputs", action="store_true")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    path = DATA / ("operators-retest.json" if args.current else "operators-first.json")
    if args.record:
        report = evaluate(args.current)
        verify(report)
        with path.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, indent=2)
            f.write("\n")
    report = json.loads(path.read_bytes())
    verify(report)
    if args.inputs and evaluate(args.current) != report:
        raise ValueError("Source replay differs")
    if args.current:
        first = json.loads((DATA / "operators-first.json").read_bytes())
        verify(first)
        for label, batch in report.items():
            previous = [dict(r, revised=r["baseline"]) for r in batch["details"]]
            if previous != first[label]["details"]:
                raise ValueError("Baseline or membership changed")
    for label, batch in report.items():
        print(label, batch["summary"]["metrics"]["revised"])
    print("Verified 22 MARTA and TfL records plus two separate Perth development passages.")


if __name__ == "__main__":
    main()
