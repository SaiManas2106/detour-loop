"""Check what the local step classifier had really never seen in the last holdout."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.route_study import DATA, LOCKS, METHODS, first


def read(group):
    return json.loads((DATA / f"route-{group}.json").read_bytes())["details"]


def calculate():
    known = [r for k in LOCKS for r in read(k)]
    last = read("remaining")
    # Replaying the original and revised classifiers must use identical
    # documents and references. Prevent a changed denominator at publication.
    for group in [*LOCKS, "remaining"]:
        old = json.loads((DATA / f"steps-{group}.json").read_bytes())["details"]
        for a, b in zip(old, read(group), strict=True):
            if (any(a[k] != b[k] for k in ("id", "url", "sha256", "station", "expected"))
                    or a["rules"] != b["baseline"]):
                raise ValueError("Check prior and revised membership or baseline")
    prior = {key for row in known for key in row["prompts"]}
    seen = {key for row in last for key in row["prompts"]}
    if ({r["sha256"] for r in known} & {r["sha256"] for r in last}
            or {r["station"] for r in known} & {r["station"] for r in last}):
        raise ValueError("Check the station split")
    unique = []
    unmatched = 0
    for row in last:
        # Keep each ID on a route if none of its marked occurrences appeared
        # on the old routes. Keep all missed IDs without a candidate.
        overlap = set()
        available = set()
        for key, vote in zip(row["prompts"], row["votes"], strict=True):
            available.add(vote[0])
            if key in prior:
                overlap.add(vote[0])
        unmatched += len(set(row["expected"]) - available)
        unique.append({**row, **{k: sorted(set(row[k]) - overlap) for k in ("expected", *METHODS)}})
    return dict(prompts=len(seen), previously_seen=len(prior & seen), new=len(seen - prior),
                missing_candidates=unmatched, unseen_codes_only=first.summarize(unique, METHODS))


if __name__ == "__main__":
    report = calculate()
    last = read("remaining")
    print("Distinct station names with a positive", len({r["station"] for r in last if r["expected"]}))
    print("Distinct station/label pairs", len({(r["station"], k) for r in last for k in r["expected"]}))
    print("New marked model inputs", report["new"], "of", report["prompts"])
    print("Expected IDs without candidates", report["missing_candidates"])
    for key, result in report["unseen_codes_only"]["metrics"].items():
        print(key, result["tp"], "correct", result["fp"], "extra", result["fn"], "missed")
    print("Checked route, station and prompt overlap on the last holdout")
