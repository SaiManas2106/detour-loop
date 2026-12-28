"""Station-grouped access directory evaluation with no service status inference."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from guide import read_station
from tools.cross_agency import summary
from tools.operator_check import extract, DATA, RX
from tools.guide_source import read_guide

PROSE = {k: re.compile(v, re.I) for k, v in json.loads(
    (ROOT / "tools/guide_prose.json").read_bytes()).items()}
FIRST = {k: re.compile(v, re.I) for k, v in json.loads(
    (ROOT / "tools/guide_first.json").read_bytes()).items()}
SOURCE = ROOT / "artifacts/dec28-agencyC"
DIGEST = "f1eb2c653380f3e6a9c853cef63857b7e10b4e43fbe973657659a48d0d0d0164"


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def samples(pdf=None):
    if pdf:
        rows = read_guide(pdf)
    else:
        raw = (SOURCE / "rows.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != DIGEST:
            raise ValueError("Guide sample changed")
        rows = json.loads(raw)
        labels = json.loads((SOURCE / "second.json").read_bytes())
        if {r["id"]: sorted(r["expected"]) for r in rows} != labels:
            raise ValueError("Resolve second reading before testing")
    if len({r["station"] for r in rows}) != 218 or len(rows) != 218:
        raise ValueError("Duplicate or missing station")
    return sorted(rows, key=lambda r: digest(r["station"]))


def evaluate(part, pdf, current=False):
    records = samples(pdf)
    rows = records[:44] if part == "dev" else records[44:]
    results, parity = [], []
    for r in rows:
        result = read_station(r["text"], RX if current else FIRST)
        baseline, _ = extract(r["text"], PROSE)
        parity.append([r["text"], result])
        results.append(dict(id=r["id"], station=digest(r["station"]),
                            sha256=digest(" ".join(r["text"].lower().split())),
                            page=int(r["url"].split("#page=")[1]), expected=sorted(r["expected"]),
                            baseline=baseline, revised=result["ids"], unresolved=result["unresolved"]))
    if current and shutil.which("node"):
        script = """
        const fs = require('node:fs'), assert = require('node:assert/strict');
        require('./web/inspect.js');
        for (const [text, expected] of JSON.parse(fs.readFileSync(0,'utf-8'))) {
          assert.deepEqual(globalThis.DetourAudit.readStation(text),expected);
        }
        """
        subprocess.run(["node", "-e", script], cwd=ROOT, input=json.dumps(parity).encode(), check=True)
    return dict(part=part, details=results, summary=summary(results))


def verify(report, part):
    rows = report["details"]
    if (report["part"] != part or report["summary"] != summary(rows)
            or len(rows) != (44 if part == "dev" else 174)):
        raise ValueError("Guide metrics or membership changed")
    if part == "test":
        prior = json.loads((DATA / "guide-dev.json").read_bytes())
        verify(prior, "dev")
        rows = prior["details"] + rows
    for key in ("id", "station", "sha256"):
        if len(set(r[key] for r in rows)) != len(rows):
            raise ValueError("Repeated station, identifier or complete passage")
    if [r["station"] for r in rows] != sorted(r["station"] for r in rows):
        raise ValueError("Predeclared split changed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", action="store_true", help="Use the revised directory parser")
    parser.add_argument("--inputs", action="store_true", help="Use the local labeled snapshot")
    parser.add_argument("--pdf", type=Path, help="Verify against a local copy of the exact source PDF")
    parser.add_argument("--record", choices=("dev", "test"))
    args = parser.parse_args()
    for part in ("dev", "test"):
        suffix = "-retest" if args.current else ""
        path = DATA / f"guide-{part}{suffix}.json"
        if part == args.record:
            report = evaluate(part, args.pdf, args.current)
            verify(report, part)
            with path.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(report, f, indent=2)
                f.write("\n")
        report = json.loads(path.read_bytes())
        verify(report, part)
        if (args.inputs or args.pdf) and evaluate(part, args.pdf, args.current) != report:
            raise ValueError("Snapshot changed")
        if args.current:
            first = json.loads((DATA / f"guide-{part}.json").read_bytes())
            verify(first, part)
            for before, after in zip(first["details"], report["details"]):
                for key in ("id", "station", "page", "sha256", "expected", "baseline"):
                    if before[key] != after[key]:
                        raise ValueError("Membership or labels changed")
                if (set(before["revised"]) & set(after["expected"])) - set(after["revised"]):
                    raise ValueError("Previously correct guide ID lost")
        print(part, report["summary"])
        print("Stations with a row requiring review", sum(bool(r["unresolved"]) for r in report["details"]))
        if args.record == part:
            break


if __name__ == "__main__":
    main()
