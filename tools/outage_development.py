"""Verify development results without counting known Sound Transit notices as fresh."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import outage_study as first
from tools.cross_agency import LOCKS, inputs

DATA = first.DATA / "outage-development.json"


def originals():
    return {"development": [dict(id=k, agency="Sound Transit (ST Live archive)", station=station, text=t,
                             expected=expected, url=url) for k, url, station, t, expected in inputs("dev")]}


def verify(report, private=False):
    first.verify(report, {}, None)
    if report["development_digests"] != list(LOCKS["dev"]):
        raise ValueError("Check prior notice selection")
    fixed = json.loads((first.DATA / "cross-dev.json").read_bytes())["details"]
    rows = report["details"]
    for row, frozen in zip(rows, fixed, strict=True):
        if any(row[k] != frozen[k] for k in ("id", "url", "sha256", "expected")):
            raise ValueError("Changed development case")
    if private:
        for original, row in zip(originals()["development"], rows, strict=True):
            votes = {k: row[k] for k in ("prior", "votes", "times_ms", "oversized")}
            if first.record("development", original, votes) != row:
                raise ValueError("Changed vote or text")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", action="store_true")
    args = parser.parse_args()
    report = json.loads(DATA.read_bytes())
    verify(report, args.inputs)
    first.show(report)
