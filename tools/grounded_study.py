"""Verify the frozen binary lift-ID comparison or capture a private local run."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import local_study as first
from tools.canada import ELEVENTH
from tools.operator_check import extract, parity, DATA
import focused_reader as focused
import grounded_reader as reader
import local_reader as local

FROZEN = (ROOT / "tools/twelfth_language.json").read_bytes().replace(b"\r\n", b"\n")
if hashlib.sha256(FROZEN).hexdigest() != "b4ecaf3acf747f85b4302d814a96a66f121c4f8b5527a595e0a8b259cdf0a68b":
    raise ValueError("Check original candidate grammar")
TWELFTH = {k: re.compile(v, re.I) for k, v in json.loads(FROZEN).items()}

LATER = (ROOT / "tools/thirteenth_language.json").read_bytes().replace(b"\r\n", b"\n")
if hashlib.sha256(LATER).hexdigest() != "2e9f8725a1b9df0bdb5c525b0a09e2d93f4c739e93685328a1527f0264b27d2b":
    raise ValueError("Check highlighted comparison grammar")
THIRTEENTH = {k: re.compile(v, re.I) for k, v in json.loads(LATER).items()}

SOURCES = {
    "retest": first.LOCK,
    "confirm": {"confirm": "605416b92bf9eefc33894e4f035174bdfd956e1ea26c8f805d0524afd71bd064"},
    "extra": {"extra": "be0a1f71e8f0382d508f43c0034c4c0df154245e04b103279ab56b76484ebff2"},
}
FRESH = {
    "final": {"final": "3162be7b4f09a46dcca2a1604e4ac715717d27a0ac750d0f9e7c6be3c11eb0c8"},
    "transit": {"transit": "6e8adae1b82dd4697702fc35c56a3774b9019ae792b2b43656a87897865803ff"},
}


def prompt_hash(highlight):
    if highlight:
        return first.sha(json.dumps([focused.messages(""), focused.SCHEMA], sort_keys=True))
    return first.sha(reader.PROMPT)


# A map lists options for reaching a floor. Primary criterion requires a
# passenger instruction. Recalculate with all four possible links as well.
ALTERNATE = {"confirm9-005": ["C", "D", "G", "H"]}
METHODS = ("baseline", "rules", "model", "combined")


def samples(group):
    seen = set()
    for name, locks in {**SOURCES, **FRESH}.items():
        rows = first.load(locks, ALTERNATE)
        for row in rows:
            key = re.sub(r"\W", "", row["text"].casefold())
            if key in seen:
                raise ValueError("Repeated passage between samples")
            seen.add(key)
        if name == group:
            return rows
    raise ValueError("Unknown group")


def totals(rows):
    result = first.summarize(rows, METHODS)
    result["calls"] = sum(len(r["votes"]) for r in rows)
    result["bypassed"] = sum(not r["votes"] for r in rows)
    result["candidates_missed"] = sum(len(set(r["expected"]) - r["votes"].keys()) for r in rows)
    result["call_failures"] = sum(v == "FAILED" for r in rows for v in r["votes"].values())
    return result


def summarize(rows):
    scores = {"primary": totals(rows)}
    if any(r["id"] in ALTERNATE for r in rows):
        scores["alternative"] = totals([dict(r, expected=ALTERNATE.get(r["id"], r["expected"])) for r in rows])
    return scores


def record(row, i, group, highlight, votes=None):
    text = row["text"]
    baseline, _ = extract(text, ELEVENTH)
    if votes is None:
        decision = focused.infer(text, THIRTEENTH) if highlight else reader.infer(text, TWELFTH)
    else:
        decision = reader.decide(text, votes, THIRTEENTH if highlight else TWELFTH)
    return dict(id=f"notice-{i:03d}" if group == "retest" else row["id"], agency=row["agency"],
                station=row["station"], url=row["url"], sha256=first.sha(text),
                expected=sorted(row["expected"]), baseline=baseline, **decision)


def capture(group, highlight):
    rows = samples(group)
    runtime = local.identity()
    runtime["prompt_sha256"] = prompt_hash(highlight)
    details = [record(row, i, group, highlight) for i, row in enumerate(rows, 1)]
    return dict(inputs={**SOURCES, **FRESH}[group], runtime=runtime, scores=summarize(details), details=details)


def verify(group, report, inputs=False, highlight=False):
    rows = report["details"]
    if (report["inputs"] != {**SOURCES, **FRESH}[group] or report["runtime"]["digest"] != local.DIGEST
            or report["runtime"]["options"] != local.OPTIONS
            or report["runtime"]["prompt_sha256"] != prompt_hash(highlight)
            or len({r["sha256"] for r in rows}) != len(rows)
            or len({r["id"] for r in rows}) != len(rows)
            or not rows or report["scores"] != summarize(rows)):
        raise ValueError("Unexpected inputs or estimates")
    for r in rows:
        votes = r["votes"]
        added = set(r["additions"])
        url = urlsplit(r["url"])
        if (url.scheme != "https" or url.username or set(r["spans"]) != set(votes)
                or set(votes.values()) - {"USE", "OTHER", "FAILED"}
                or r["failure"] != ("FAILED" in votes.values())
                or sorted(k for k, v in votes.items() if v == "USE") != r["model"]
                or not added <= set(r["model"]) or added & set(r["rules"])
                or sorted(set(r["rules"]) | added) != r["combined"]):
            raise ValueError("Invalid source, verdict or unexplained addition")
    if group == "retest":
        old = json.loads(first.REPORT.read_bytes())["details"]
        for before, after in zip(old, rows, strict=True):
            if any(before[k] != after[k] for k in ("id", "sha256", "expected", "baseline")):
                raise ValueError("Retest diverged from the initial sample")
    if inputs:
        checks = []
        for i, (row, r) in enumerate(zip(samples(group), rows, strict=True), 1):
            current = record(row, i, group, highlight, r["votes"])
            if any(r[k] != v for k, v in current.items()):
                raise ValueError("Changed source or prediction")
            checks.append([row["text"], extract(row["text"], THIRTEENTH if highlight else TWELFTH)[1]])
        parity(checks, json.loads(LATER if highlight else FROZEN))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", choices={**SOURCES, **FRESH})
    parser.add_argument("--highlight", action="store_true", help="Run the later highlighted-ID comparison")
    parser.add_argument("--inputs", action="store_true")
    args = parser.parse_args()
    seen = set()
    groups = {**SOURCES, **FRESH} if args.highlight else SOURCES
    if args.capture and args.capture not in groups:
        parser.error("Use --highlight for new operators")
    for group in [args.capture] if args.capture else groups:
        prefix = "focused" if args.highlight else "grounded"
        name = f"{prefix}-{group}.json"
        path = DATA / name
        if args.capture:
            path = first.INPUT / name
            if path.exists():
                raise ValueError("Keep the first run")
            report = capture(group, args.highlight)
            with path.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(report, f, indent=2)
                f.write("\n")
        report = json.loads(path.read_bytes())
        verify(group, report, args.inputs, args.highlight)
        for r in report["details"]:
            if r["sha256"] in seen:
                raise ValueError("Duplicate passage")
            seen.add(r["sha256"])
        for label, scores in report["scores"].items():
            print(group, label, scores["calls"], "calls", scores["call_failures"], "failed")
            for key, m in scores["metrics"].items():
                print(key, m["tp"], "correct", m["fp"], "extra", m["fn"], "missed", m["lost"])
    print("Verified", len(seen), "passages with binary candidate decisions")


if __name__ == "__main__":
    main()
