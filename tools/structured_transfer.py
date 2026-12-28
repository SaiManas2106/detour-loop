"""Replay the second prospective test, with no reference to hosted services."""
import argparse
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import agency_transfer as test
from tools import collect_transfer as study
from tools.train_structured import fields

LOCK = json.loads((study.DATA / "structured-lock.json").read_bytes())
REPORT = study.DATA / "structured-transfer.json"


def sources():
    prior = study.sources()
    current = study.sources(ROOT / "artifacts/outage12", LOCK, prior)
    previous = prior + [r for batch in study.old.originals().values() for r in batch]
    check(current, previous)
    return current


def check(current, previous):
    known = {urlsplit(r["url"]).hostname for r in previous}
    agencies = {r["agency"] for r in previous}
    exercises = {study.normalized(r["text"]) for r in fields()}
    for r in current:
        if (r["agency"] in agencies or urlsplit(r["url"]).hostname in known
                or study.normalized(r["text"]) in exercises):
            raise ValueError("Check publisher or training overlap")


def run(lock, report_path, load):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--inputs", action="store_true")
    args = parser.parse_args()
    inputs = load() if args.record or args.inputs else None
    if args.record:
        test.generate(report_path, lock, inputs)
    report = json.loads(report_path.read_bytes())
    test.validate(report, lock, inputs)
    test.show(report)


if __name__ == "__main__":
    run(LOCK, REPORT, sources)
