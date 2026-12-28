"""Verify the frozen 2023 advisory comparison offline without changing the first score."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import evaluate, transfer

DATA = ROOT / "data"
TARGET = DATA / "confirmation-results.json"
SAMPLE = "d406f40df409dd2a6f6f5609bdb837cc785501d1703794ce9bac315583ee8b6a"
FIRST = "dabc951685760c402534b58181225ac110af7ac4f1744bb68194684ac0378909"


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def prior_ids():
    """Compare alert IDs, independent of station name, year and facility number."""
    def read(name):
        return json.loads((DATA / name).read_text(encoding="utf-8-sig"))

    def ids(rows):
        return {str(row["id"]) for row in rows}

    incidence = read("incidence.json")
    return {
        "holdout_2024": ids(r for c in read("holdout.json") for r in c["rows"]),
        "transfer_2025": ids(r for c in read("new_sample.json") for r in c["rows"]),
        "development": ids(read("advisories.json")),
        "south_station": ids(read("south-station.json")["notices"]),
        "incidence_witnesses": {
            str(i) for group in ("explicit_end", "bounded_open_included")
            for witness in incidence[group]["witnesses"] for i in witness["alerts"]
        },
    }


def validate(cases, prior):
    if len(cases) != 32:
        raise ValueError("Expected 32 frozen pairs.")
    seen = set()
    previous = set().union(*prior.values())
    for index, case in enumerate(cases, 1):
        rows, at = case["rows"], case["at"]
        ids = {str(r["id"]) for r in rows}
        if case["id"] != f"Y23-{index:02d}" or not 1672531200 <= at < 1704067200:
            raise ValueError("Unexpected case or observation outside 2023 UTC.")
        if len(ids) != 2 or ids & seen or ids & previous:
            raise ValueError(f"{case['id']} needs two fresh alert IDs.")
        if any(r["modified"] > at or (r["closed"] is not None and r["closed"] > at) for r in rows):
            raise ValueError(f"{case['id']} contains future evidence.")
        seen.update(ids)
    return {"alert_ids": len(seen), "prior_unique_ids": len(previous),
            "prior_by_source": {key: len(ids) for key, ids in prior.items()},
            "overlap": sorted(previous & seen)}


def measure(*, use_headers=False):
    source = DATA / "confirmation.json"
    if digest(source) != SAMPLE:
        raise ValueError("Frozen 2023 cases or labels changed.")
    cases = json.loads(source.read_text(encoding="utf-8"))
    separation = validate(cases, prior_ids())
    report = transfer.compare(cases, use_headers=use_headers)
    # The 2025 helper supplies its own sample digest and a Y25-only sensitivity row.
    report["sample"] = SAMPLE
    report.pop("without_ambiguous_pair")
    report["separation"] = separation
    # Independently check the time-bound subset against the archive fields.
    for case, detail in zip(cases, report["details"], strict=True):
        visible = evaluate.latest(case["rows"], case["at"])
        bounded = {r["lift"] for r in visible if r["end"] is not None
                   and evaluate.in_window(r, case["at"])}
        expected = sorted(tuple(e) for e in case["expected"] if set(e) <= bounded)
        if expected != detail["expected_bounded"]:
            raise ValueError(f"{case['id']} bounded label disagrees with source times.")
    return report


def verify():
    if digest(TARGET) != FIRST:
        raise ValueError("Original 2023 measurement changed.")
    report = measure(use_headers=False)
    if json.dumps(report, indent=2) + "\n" != TARGET.read_text(encoding="utf-8"):
        raise ValueError("Results differ. Preserve the first run and inspect discrepancies separately.")
    return report


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    report = verify()
    print("First run on unseen 2023 cases | Descriptions only")
    for name, score in {**report["metrics"], "bounded": report["bounded"]}.items():
        print(f"{name} | {score['tp']} matched, {score['fp']} extra, {score['fn']} missed, "
              f"{score['exact']}/{report['cases']} exact pairs")
    review = report["metrics"]["review"]
    clear = transfer.metrics([d for d in report["details"] if d["id"] != "Y23-13"], "review")
    print(f"Excluding the ambiguous Lynn pair | {clear['tp']} matched, {clear['fp']} extra, "
          f"{clear['fn']} missed")
    regression = measure(use_headers=True)["metrics"]["review"]
    print(f"2023 | {report['cases']} pairs, no shared alert IDs. First run {review['tp']}/{report['links']} "
          f"review links, {review['fp']} extra. Header regression {regression['tp']}/{report['links']}, "
          f"{regression['fp']} extra.")


if __name__ == "__main__":
    main()
