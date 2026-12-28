"""Score editor *review candidates* against manually reviewed archive pairs.

Read docs/sources.md before interpreting these challenge cases. This deliberately
enriched sample cannot estimate population rates or physical accessibility.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine import inspect  # noqa: E402

HOLDOUT = ROOT / "data" / "holdout.json"
RESULTS = ROOT / "data" / "results.json"
SAMPLE_SHA256 = "3ac3aafbe0c0408a37eedacf45c5df73f3bca1a6ad21a5e78fc6668f8e28146d"


def latest(rows, at):
    """Independent as-of selection shared only by the baselines."""
    by_id = {}
    for row in rows:
        if row["modified"] <= at:
            key = row["id"]
            by_id[key] = max(by_id.get(key, -1), row["modified"])
    return [r for r in rows if r["modified"] == by_id.get(r["id"])]


def in_window(row, at):
    return (
        (row["closed"] is None or row["closed"] > at)
        and row["start"] is not None
        and row["start"] <= at
        and (row["end"] is None or row["end"] > at)
    )


def station(header):
    # The JSON "station" is the scenario key, not necessarily this lift's station.
    prefix, *_ = re.split(r"\s+elevator\s+\d+\b", header, maxsplit=1, flags=re.I)
    return prefix.strip().casefold()


def baselines(rows, at):
    visible = latest(rows, at)
    methods = {"station": set(), "number": set(), "number_as_of": set()}
    for a in visible:
        for b in visible:
            if a["id"] == b["id"]:
                continue
            edge = (a["lift"], b["lift"])
            current = in_window(a, at) and in_window(b, at)
            if current and station(a["header"]) == station(b["header"]):
                methods["station"].add(edge)
            if re.search(r"\b" + re.escape(b["lift"]) + r"\b", a["text"]):
                methods["number"].add(edge)
                if current:
                    methods["number_as_of"].add(edge)
    return methods


def edges(items):
    return {(r["from"], r["to"]) for r in items}


def ratio(top, bottom):
    return round(top / bottom, 6) if bottom else None


def evaluate(cases):
    methods = ("station", "number", "number_as_of", "review", "strict")
    counts = {method: Counter() for method in methods}
    mismatches = {method: [] for method in methods}
    details = []
    seen = set()
    for case in cases:
        rows, at = case["rows"], case["at"]
        ids = {x["id"] for x in rows}
        if len(ids) != 2 or not ids.isdisjoint(seen) or any(x["modified"] > at for x in rows):
            raise ValueError(f"{case['name']} has duplicate IDs, wrong pair size or future evidence.")
        seen.update(ids)
        predicted = baselines(rows, at)
        result = inspect(rows, at)
        strict = edges(result["conflicts"])
        possible = edges(result["possible"])
        predicted.update(strict=strict, review=strict | possible)
        expected = {tuple(edge) for edge in case["expected"]}
        details.append({
            "name": case["name"], "at": at, "alert_ids": sorted(ids),
            "expected": sorted(expected), "confirmed": sorted(strict),
            "possible": sorted(possible), "status": result["status"],
        })
        for method, flags in predicted.items():
            counts[method].update(
                tp=len(expected & flags), fp=len(flags - expected),
                fn=len(expected - flags), case_matches=int(flags == expected),
            )
            if flags != expected:
                mismatches[method].append({
                    "name": case["name"], "extra": sorted(flags - expected),
                    "missed": sorted(expected - flags),
                })
    metrics = {}
    for method, count in counts.items():
        tp = count["tp"]
        metrics[method] = dict(
            count,
            precision=ratio(tp, tp + count["fp"]),
            recall=ratio(tp, tp + count["fn"]),
        )
    return {
        "sample_sha256": SAMPLE_SHA256,
        "unit": "Unique directed lift reference per case that merits an editor's review",
        "cases": len(cases),
        "positives": sum(bool(d["expected"]) for d in details),
        "expected_edges": sum(len(d["expected"]) for d in details),
        "confirmed_edges": sum(len(d["confirmed"]) for d in details),
        "possible_edges": sum(len(d["possible"]) for d in details),
        "metrics": metrics,
        "mismatches": mismatches,
        "details": details,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Replace saved results with this run")
    args = parser.parse_args()
    raw = HOLDOUT.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != SAMPLE_SHA256:
        parser.error("Held-out sample changed. Freeze a new evaluation before scoring it.")
    report = evaluate(json.loads(raw))
    result = (json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode()
    for key, value in report.items():
        if key not in ("mismatches", "details"):
            print(f"{key}: {value}")
    if args.write:
        RESULTS.write_bytes(result)
        print("Wrote data/results.json including all discrepancies.")
    elif result != RESULTS.read_bytes().replace(b"\r\n", b"\n"):
        raise SystemExit("Results differ. Inspect the changes before updating the recorded run.")
    else:
        print("Results match data/results.json including all discrepancies.")


if __name__ == "__main__":
    main()

