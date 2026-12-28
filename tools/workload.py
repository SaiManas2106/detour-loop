"""Replay a year of hourly archive checks with and without repeated text analysis."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import engine
from desk import read

OUTPUT = ROOT / "data/workload.json"


def snapshots(revisions, times):
    """Apply changes as they arrive. A withdrawal or invalid update supersedes earlier text."""
    stream = iter(sorted(revisions, key=lambda x: x[1]))
    current = {}
    row = next(stream, None)
    for at in times:
        while row and row[1] <= at:
            key, modified, effect, closed, start, end, lift, header, text, _ = row
            current.pop(key, None)
            identity = engine.SINGLE.search(header or "")
            if effect == "ELEVATOR_CLOSURE" and identity and identity[1] == str(lift):
                current[key] = dict(id=str(key), modified=modified, closed=closed,
                                    lift=str(lift), start=start, end=end,
                                    header=header, text=text or "")
            row = next(stream, None)
        yield at, [r for r in current.values() if r["closed"] is None or r["closed"] > at]


def inputs(path):
    import duckdb
    from tools.scan_archive import SQL, epoch
    cohort = read("incidence.json")
    if not path.is_file() or any(ch in str(path) for ch in "*?[]"):
        raise ValueError("Supply the local archive file.")
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != cohort["sha256"]:
            raise ValueError("This is not the December 28 archive. Keep the two measurements separate.")
    lo, hi = epoch("2026-01-01"), epoch("2026-12-28")
    with duckdb.connect(":memory:", config=dict(threads=3, autoload_known_extensions=False,
                                              autoinstall_known_extensions=False)) as db:
        rows = db.execute(SQL, dict(file=str(path.resolve()), start=lo, stop=hi)).fetchall()
    if (len(rows) != cohort["cohort"]["revisions"]
            or len({(r[0], r[1]) for r in rows}) != len(rows)):
        raise ValueError("A revision was lost or has ambiguous versions.")
    return list(snapshots(rows, range(lo, hi, 3600)))


def execute(batch, cached):
    reader = engine.InstructionCache() if cached else None
    start = time.perf_counter()
    outcomes = [engine.inspect(rows, at, reader=reader) for at, rows in batch]
    duration = time.perf_counter() - start
    return outcomes, reader.stats() if reader else None, duration


def compare(batch, rounds):
    durations = [[], []]
    for i in range(rounds):
        both = {}
        for use in (i % 2, 1 - i % 2):
            outcomes, stats, duration = execute(batch, bool(use))
            durations[use].append(round(1000 * duration, 2))
            both[use] = outcomes
            if use:
                cache = stats
        if both[0] != both[1]:
            raise ValueError("Decision or evidence changed.")
        if i == 0:
            digest = hashlib.sha256()
            states = Counter()
            reads = 0
            for state in both[0]:
                digest.update(json.dumps(state, sort_keys=True, separators=(",", ":")).encode())
                reads += sum(n["state"] in ("active", "open") for n in state["notices"])
                states[state["status"]] += 1
            if reads != cache.hits + cache.misses:
                raise ValueError("Incomplete instruction counts.")
            counts = dict(observations=len(batch), states=dict(sorted(states.items())), reads=reads,
                         parses=cache.misses, reused=cache.hits, max_entries=cache.maxsize,
                         output_sha256=digest.hexdigest())
        del both, outcomes
    return counts, durations


def validate(record):
    c = record["counts"]
    if (record["archive"] != read("incidence.json")["sha256"]
            or c["reads"] != c["reused"] + c["parses"] or c["observations"] != 361 * 24
            or c["observations"] != sum(c["states"].values()) or c["max_entries"] != 256
            or len(c["output_sha256"]) != 64 or c["reused"] <= 0):
        raise ValueError("Workload result does not reconcile.")
    for key in ("full_ms", "cached_ms"):
        if len(record[key]) != 6 or min(record[key]) <= 0:
            raise ValueError("A paired time is missing.")
    return c


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record and not args.archive:
        parser.error("--record needs --archive")
    if args.archive:
        batch = inputs(args.archive)
        counts, timings = compare(batch, 6 if args.record else 1)
        if args.record:
            record = dict(archive=read("incidence.json")["sha256"], counts=counts,
                          full_ms=timings[0], cached_ms=timings[1])
            validate(record)
            OUTPUT.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    record = read("workload.json")
    c = validate(record)
    if args.archive and counts != c:
        raise ValueError("Historical outputs differ from the recorded benchmark.")
    print("Archive rerun" if args.archive else "Recorded totals", c)
    print("Recorded medians (ms)", *(statistics.median(record[k]) for k in ("full_ms", "cached_ms")))


if __name__ == "__main__":
    main()
