"""Replay a single reviewer's queue over fixed, historical MBTA conflict windows."""
import argparse
from collections import Counter
import hashlib
from heapq import heappop, heappush
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import recheck

SOURCE = "09d98ed84b4a1d6ef51e0b41ebb95baad440ccf3c09fa49955930cf4beb7213c"
BUDGETS = (0, 15, 30, 60, 120, 300, 600, 900, 1800)
PERIODS = {"starts": 0, "publication": 0, "5min": 300, "15min": 900, "hour": 3600}
RESULTS = ROOT / "data" / "review-capacity.json"
DEST = ROOT / "artifacts" / "Review-window.html"


def cohorts():
    raw = recheck.RESULT.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != SOURCE:
        raise ValueError("Check the locked historical input")
    data = json.loads(raw)
    if recheck.summary(data) != data["summary"] or data["summary"]["disagreements"]:
        raise ValueError("Detection baseline changed")
    both = []
    for row in data["pairs"]:
        parts = []
        for s in row["segments"]:
            if len(s["numeric"]) != 2:
                break
            parts.append(s)
        if parts:
            both.append(dict(row, segments=parts))
    return {"all": data["pairs"], "reciprocal": both}


def simulate(items, seconds, policy, offset=0, *, isolated=False):
    """First flag per pair. A queued or in-progress pair never creates a second job."""
    period = PERIODS[policy]
    if (type(seconds) is not int or seconds < 0 or type(offset) is not int
            or not 0 <= offset < max(period, 1)):
        raise ValueError("Invalid budget or offset")
    queue, rows, out = [], {}, {}
    for pair in items:
        recheck.check(pair)
        key = tuple(pair["ids"])
        parts = pair["segments"]
        if key in rows or not all(s["desk"] for s in parts):
            raise ValueError("Expected distinct continuously flagged pairs")
        rows[key] = parts
        wait = recheck.delay(pair, period=period, offset=offset, clock=policy != "publication")
        first = None if wait is None else parts[0]["start"] + wait
        out[key] = dict(ids=list(key), flag=first, attempts=[], result="unseen")
        if first is not None:
            heappush(queue, (first, key))
    free = 0
    while queue:
        ready, key = heappop(queue)
        current, parts = out[key], rows[key]
        start = ready if isolated else max(ready, free)
        # Only the queue order and the latest visible version determine what gets read.
        version = next((i for i, s in enumerate(parts) if s["start"] <= start < s["end"]), None)
        if version is None:
            current["result"] = "changed" if current["attempts"] else "queued"
            continue
        free = start + seconds
        same = free < parts[version]["end"]
        current["attempts"].append(dict(ready=ready, start=start, end=free, version=version, valid=same))
        if same:
            current["result"] = "finished"
        elif free < parts[-1]["end"]:
            # The editor sees a new version on confirmation. Full effort has been spent.
            heappush(queue, (free, key))
        else:
            current["result"] = "changed"
    return list(out.values())


def totals(rows):
    counts = Counter(r["result"] for r in rows)
    attempts = [a for row in rows for a in row["attempts"]]
    wasted = [a for a in attempts if not a["valid"]]
    return dict(finished=counts["finished"], queued=counts["queued"], changed=counts["changed"],
                unseen=counts["unseen"], attempts=len(attempts), invalid=len(wasted),
                invalid_seconds=sum(a["end"] - a["start"] for a in wasted))


def assess(items, seconds, policy):
    runs = [simulate(items, seconds, policy, offset)
            for offset in range(0, max(1, PERIODS[policy]), 60)]
    finished = [totals(r)["finished"] for r in runs]
    separate = simulate(items, seconds, policy, isolated=True)
    stats = totals(runs[0])
    if not seconds:
        target = recheck.measure(items)
        expected = (target["triggered"]["0"] if policy == "starts" else target["publication"]
                    if policy == "publication" else target["fixed"][str(PERIODS[policy] // 60)])
        if (stats["finished"] != expected["seen"] or stats["invalid"] or
                (PERIODS[policy] and (min(finished), max(finished)) !=
                 (expected["min_seen"], expected["max_seen"]))):
            raise ValueError("Different zero-duration result")
    return dict(**stats, low=min(finished), high=max(finished), isolated=totals(separate)["finished"],
                cases=runs[0])


def study():
    return {name: {str(t): {policy: assess(items, t, policy) for policy in PERIODS}
                   for t in BUDGETS} for name, items in cohorts().items()}


def compact(values):
    """Retain the outcome of every pair in input order without saving duplicate timelines."""
    saved = {}
    for cohort, budgets in values.items():
        saved[cohort] = {}
        for t, policies in budgets.items():
            saved[cohort][t] = {}
            for policy, report in policies.items():
                counts = {k: v for k, v in report.items() if k != "cases"}
                counts["outcomes"] = [s["result"] for s in report["cases"]]
                saved[cohort][t][policy] = counts
    return saved


def report_page(values):
    template = (ROOT / "web" / "capacity.html").read_text(encoding="utf-8")
    if template.count("__REPORT__") != 1:
        raise ValueError("Check page template")
    obj = {"policies": list(PERIODS), "durations": BUDGETS, "pairs": cohorts(), "runs": values}
    payload = json.dumps(obj, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    return template.replace("__REPORT__", payload).encode("utf-8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--record", action="store_true", help="Save first comparison once")
    mode.add_argument("--check", action="store_true", help="Check the offline page for changes")
    args = cli.parse_args()
    values = study()
    summary = compact(values)
    if args.record:
        with RESULTS.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(summary, f, indent=2)
            f.write("\n")
    if json.loads(RESULTS.read_bytes()) != summary:
        raise ValueError("Historical completion results changed")
    if not args.record:
        html = report_page(values)
        if args.check:
            if not DEST.is_file() or DEST.read_bytes() != html:
                raise ValueError("Missing or stale replay")
        else:
            DEST.parent.mkdir(exist_ok=True)
            DEST.write_bytes(html)
    for name in values:
        print(name, "5 min per attempt", {k: v["finished"] for k, v in summary[name]["300"].items()})


if __name__ == "__main__":
    main()
