"""Replay review schedules against the first bounded reference window per alert pair."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import engine
import revisions

DATA = ROOT / "data"
RESULT = DATA / "review-schedules.json"
START, STOP = 1546300800, 1798416000  # 2019-01-01 through 2026-12-27 UTC


def windows(spans):
    """Use only the independent numeric screen. Never filter on a desk outcome."""
    by_lift = defaultdict(list)
    for row in spans:
        if row.explicit_end:
            by_lift[row.facility].append(row)
    pieces = defaultdict(dict)
    for group in by_lift.values():
        for left in group:
            for code in left.refs:
                for right in by_lift.get(code, ()):
                    if left.alert == right.alert:
                        continue
                    a, b = sorted((left, right), key=lambda s: s.alert)
                    lo, hi = max(a.start, b.start), min(a.end, b.end)
                    if lo < hi:
                        pieces[a.alert, b.alert][lo, hi] = (a, b)
    for key in sorted(pieces):
        parts = []
        for (lo, hi), (a, b) in sorted(pieces[key].items()):
            if parts:
                last = parts[-1]
                if lo != last[1] or (a.facility, b.facility) != (last[2].facility, last[3].facility):
                    break
            parts.append((lo, hi, a, b))
        yield parts


def describe(parts, sources):
    """Only show the two versions published by each observation, with no closing lookahead."""
    _, _, a, b = parts[0]
    entry = dict(ids=[a.alert, b.alert], lifts=[a.facility, b.facility], segments=[])
    for lo, hi, a, b in parts:
        rows = [sources[s.alert, s.modified] for s in (a, b)]
        if any(n["modified"] > lo for n in rows):
            raise ValueError("Future source in timing comparison")
        published = any(n["modified"] == lo for n in rows)
        prior = engine.snapshot(rows, lo-1)
        reminder = revisions.next_review(prior, lo-1)
        clock = bool(reminder and reminder["at"] == lo and reminder["start"])
        report = engine.inspect(rows, lo)
        if any(n["state"] != "active" for n in report["notices"]):
            raise ValueError("Inconsistent source state")
        numeric = sorted(i for i, (src, dst) in enumerate(((a, b), (b, a))) if dst.facility in src.refs)
        flags = sorted({entry["ids"].index(int(e["source"])) for e in report["conflicts"]})
        entry["segments"].append(dict(start=lo, end=hi, published=published, clock=clock,
                                      numeric=numeric, desk=flags))
    return entry


def collect(path):
    from tools import scan_archive
    import duckdb

    if not path.is_file() or any(ch in str(path) for ch in "*?[]"):
        raise ValueError("Supply the local archive file without wildcards")
    with path.open("rb") as stream:
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
    if sha != json.loads((DATA / "incidence.json").read_bytes())["sha256"]:
        raise ValueError("The study requires the recorded archive snapshot")
    counts, spans = scan_archive.collect(path, START, STOP)
    pairs = list(windows(spans))
    explicit = scan_archive.screen([s for s in spans if s.explicit_end])
    if len(pairs) != explicit["overlapping_pairs_at_least_one_reference"]:
        raise ValueError("Independent count differs")
    required = {(s.alert, s.modified) for parts in pairs for piece in parts for s in piece[2:]}
    sources = {}
    config = dict(threads=3, autoinstall_known_extensions=False, autoload_known_extensions=False)
    with duckdb.connect(":memory:", config=config) as db:
        records = db.execute(scan_archive.SQL, {"file": str(path), "start": START, "stop": STOP})
        for key, t, _, _, start, end, lift, header, text, _ in records.fetchall():
            if (key, t) in required:
                if (key, t) in sources:
                    raise ValueError("Ambiguous recorded source")
                sources[key, t] = dict(id=str(key), modified=t, start=start, end=end, lift=lift,
                                       header=header or "", text=text or "")
    results = [describe(parts, sources) for parts in pairs]
    return dict(provider="MassDOT via MBTA LAMP", sha256=sha, first=START, stop=STOP,
                counts=counts, eligible=explicit["eligible_alerts"], pairs=results,
                example=illustration(results, sources, path))


def illustration(results, sources, path):
    """Check all three views of the post-hoc illustration against fresh as-of queries."""
    from tools import watch
    pair = next(x for x in results if x["ids"] == [641743, 641744])
    segment, = pair["segments"]
    start, end = segment["start"], segment["end"]
    published = max(t for key, t in sources if key in pair["ids"] and t <= start)
    if delay(pair, clock=False) is not None or not published < start:
        raise ValueError("Check scheduled example")
    points = []
    for at in (published, start, end):
        rows = [r for r in watch.load(path, at) if int(r["id"]) in pair["ids"]]
        if any(not r["header"].startswith("Quincy Adams Elevator") for r in rows):
            raise ValueError("Check example station")
        report = engine.inspect(rows, at)
        points.append(dict(at=at, states={r["lift"]: r["state"] for r in report["notices"]},
                           next_review=revisions.next_review(report["notices"], at),
                           directions=sorted([e["from"], e["to"]] for e in report["conflicts"])))
    if (points[0]["next_review"]["at"] != start or points[0]["directions"] or
            len(points[1]["directions"]) != 2 or points[2]["states"]):
        raise ValueError("Check as-of state transitions")
    return dict(station="Quincy Adams", ids=pair["ids"], points=points)


def check(item):
    start = item["segments"][0]["start"]
    if len(set(item["ids"])) != 2 or len(set(item["lifts"])) != 2:
        raise ValueError("Ambiguous pair")
    for segment in item["segments"]:
        if not (START <= start == segment["start"] < segment["end"] <= STOP):
            raise ValueError("Invalid or discontinuous interval")
        if not segment["numeric"] or not set(segment["desk"] + segment["numeric"]) <= {0, 1}:
            raise ValueError("Invalid directed references")
        start = segment["end"]


def delay(item, *, period=0, offset=0, lag=0, clock=True):
    """Seconds to first visible flag, or None. Re-read the current segment after a lag."""
    rows = item["segments"]
    start = rows[0]["start"]
    if period:
        for s in rows:
            tick = s["start"] + (offset - s["start"]) % period
            if s["desk"] and tick < s["end"]:
                return tick-start
    else:
        for s in rows:
            if s["published"] or (clock and s["clock"]):
                when = s["start"] + lag
                if any(r["desk"] and r["start"] <= when < r["end"] for r in rows):
                    return when-start
    return None


def measure(items):
    def stats(**options):
        waits = [delay(p, **options) for p in items]
        seen = [n for n in waits if n is not None]
        return dict(seen=len(seen), missed=len(items)-len(seen),
                    median_seconds=median(seen) if seen else None,
                    max_seconds=max(seen, default=None))

    fixed = {}
    for minutes in (5, 15, 30, 60):
        variants = [stats(period=minutes*60, offset=k*60) for k in range(minutes)]
        counts = [r["seen"] for r in variants]
        fixed[str(minutes)] = dict(**variants[0], min_seen=min(counts), max_seen=max(counts))
    return dict(windows=len(items), fixed=fixed, publication=stats(clock=False),
                triggered={str(m): stats(lag=m*60) for m in (0, 1, 5, 15)})


def summary(cohort):
    items = cohort["pairs"]
    if len(items) != len({tuple(row["ids"]) for row in items}):
        raise ValueError("Duplicate alert pair")
    for item in items:
        check(item)
    # Also ask the stricter question, whether both references are still visible.
    both = []
    for row in items:
        parts = []
        for s in row["segments"]:
            if len(s["numeric"]) != 2:
                break
            parts.append({**s, "desk": s["desk"] if len(s["desk"]) == 2 else []})
        if parts:
            both.append(dict(row, segments=parts))
    return dict(all=measure(items), reciprocal_at_start=measure(both),
                distinct_lift_pairs=len({tuple(sorted(p["lifts"])) for p in items}),
                segment_count=sum(len(p["segments"]) for p in items),
                disagreements=sum(s["numeric"] != s["desk"] for p in items for s in p["segments"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    saved = json.loads(RESULT.read_bytes())
    if (saved["first"], saved["stop"], saved["sha256"]) != (
            START, STOP, json.loads((DATA / "incidence.json").read_bytes())["sha256"]):
        raise ValueError("Check cohort")
    totals = saved.pop("summary")
    point, live, gone = saved["example"]["points"]
    sample = next(x for x in saved["pairs"] if x["ids"] == saved["example"]["ids"])
    if (point["next_review"]["at"] != live["at"] or sample["segments"][0]["start"] != live["at"]
            or sample["segments"][-1]["end"] != gone["at"] or delay(sample, clock=False) is not None):
        raise ValueError("Check timing example")
    if summary(saved) != totals or (args.archive and collect(args.archive) != saved):
        raise ValueError("Review schedule records changed")
    print("Review windows", totals["all"]["windows"], "segments", totals["segment_count"],
          "numeric differences", totals["disagreements"])


if __name__ == "__main__":
    main()
