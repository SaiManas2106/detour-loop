"""Rehearse the local watch between recorded Boston observations. No network or credentials."""
import argparse
from bisect import bisect_left
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone, timedelta
from hashlib import file_digest
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import desk
import engine
import revisions
from watch import LocalWatch

REPORT = ROOT / "docs" / "between-checks.md"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def original(path):
    """Optional independent re-extraction of the ten source histories through the last checks."""
    import duckdb

    if not path.is_file() or any(ch in str(path) for ch in "*?[]"):
        raise ValueError("Provide the original local Parquet file")
    with path.open("rb") as stream:
        require(file_digest(stream, "sha256").hexdigest() == desk.read("incidence.json")["sha256"],
                "Different LAMP snapshot")
    stops = {str(r["id"]): engine.CASES[r["station"]]["times"][-1] for r in desk.ADVISORIES}
    with duckdb.connect(":memory:", config=dict(threads=3, autoload_known_extensions=False,
                                                autoinstall_known_extensions=False)) as db:
        raw = db.execute("""SELECT DISTINCT id, last_modified_timestamp, closed_timestamp,
            "active_period.start_timestamp", "active_period.end_timestamp", "informed_entity.facility_id",
            "header_text.translation.text", "description_text.translation.text"
            FROM read_parquet($file) WHERE id IN (SELECT unnest($ids))""",
            dict(file=str(path.resolve()), ids=list(map(int, stops)))).fetchall()
    actual = [(str(k), t, c, start, end, str(lift), h or "", b or "")
              for k, t, c, start, end, lift, h, b in raw if t <= stops[str(k)]]
    expected = [(str(r["id"]), r["modified"], r["closed"], r["start"], r["end"],
                 r["lift"], r["header"], r["text"]) for r in desk.ADVISORIES
                if r["modified"] <= stops[str(r["id"])]]
    require(Counter(actual) == Counter(expected), "Different source history or wording")
    return len(stops), len(expected)


def records(station):
    return [r for r in desk.ADVISORIES if r["station"] == station]


def boundaries(rows, first, last):
    """Reference intervals reconstructed after the fact, without the engine or its clock."""
    expected = {first}
    for key in {r["id"] for r in rows}:
        series = sorted((r for r in rows if r["id"] == key), key=lambda r: r["modified"])
        for i, row in enumerate(series):
            at = row["modified"]
            through = series[i+1]["modified"] if i+1 < len(series) else last+1
            require(through > at or at > last, "Ambiguous order")
            if first < at <= last:
                expected.add(at)
            if row["closed"] is not None:
                require(row["closed"] <= at, "A withdrawal cannot come from the future")
                continue
            start = row.get("impact_start", row["start"])
            end = row.get("impact_end", row["end"])
            if start is None or (end is not None and end <= start):
                continue
            for edge in (start, end):
                if edge is not None and max(first, at) < edge < through and edge <= last:
                    expected.add(edge)
    return sorted(expected)


def coverage(times, last, period):
    """Test every whole-second offset, always including both ends of the observation window."""
    totals = []
    first = times[0]
    for phase in range(period):
        polls = sorted({first, last, *range(first+phase, last, period)})
        totals.append(sum(polls[bisect_left(polls, a)] < b for a, b in zip(times, [*times[1:], last+1])))
    return min(totals), max(totals)


def compact(state):
    return dict(at=state["at"], status=state["status"],
                versions={str(r["id"]): r["modified"] for r in state["notices"]},
                alerts={str(r["id"]): r["state"] for r in state["notices"]},
                lines={r["id"]: r["action"] for r in state["drafts"]})


def simulate(station, interval=60):
    """Play one minute ticks plus publications. Only deadlines already announced can wake the watch."""
    require(type(interval) is int and interval > 0, "Expected a positive polling interval")
    first, *_, last = engine.CASES[station]["times"]
    rows = records(station)
    arrivals = {r["modified"] for r in rows if first < r["modified"] <= last}
    external = sorted({first, last, *arrivals, *range(first, last, interval)})
    events = []
    checks = quiet = rejected = 0
    due = previous = None
    with closing(LocalWatch()) as watch:
        for tick in external:
            while True:
                at = min(due, tick) if due is not None else tick
                current = watch.check(station, at)
                checks += 1
                require(current["connector"] == "local", "Unexpected search")
                if current["changed"]:
                    require(not current["checked"], "An old mark cleared new evidence")
                    if previous is not None:
                        try:
                            watch.check(station, at, dict(checked=True, version=previous))
                        except ValueError as exc:
                            require("Evidence changed" in str(exc), "Wrong reason for rejection")
                            rejected += 1
                        else:
                            raise ValueError("Stale mark was accepted")
                        require(not watch.check(station, at)["checked"], "Stale mark changed the review")
                    events.append(compact(current))
                    previous = current["version"]
                    saved = watch.check(station, at, dict(checked=True, version=previous))
                    require(saved["checked"] and not saved["changed"] and compact(saved) == events[-1],
                            "Acknowledgement altered a recommendation")
                else:
                    require(current["checked"] and current["version"] == previous and
                            compact(current) == dict(events[-1], at=at), "Quiet check lost a mark or hid a change")
                    quiet += 1
                upcoming = current["next_review"]
                due = upcoming["at"] if upcoming else None
                require(due is None or due > at, "Clock did not advance")
                if at == tick:
                    break
        count, = watch.db.execute("SELECT COUNT(*) FROM watch_reviews").fetchone()
        require(count == len(events), "Duplicate or missing reviews")
    times = boundaries(rows, first, last)
    require(times == [e["at"] for e in events], "Publication interval check disagrees")
    pairs = list(zip(events, events[1:]))
    clock = sum(a["versions"] == b["versions"] for a, b in pairs)
    same = sum(a["status"] == b["status"] for a, b in pairs)
    require(quiet + len(events) == checks and rejected == len(events)-1, "Review counts disagree")
    return dict(station=station, checks=checks, quiet=quiet, events=events, clock=clock,
                same=same, rejected=rejected, minute=coverage(times, last, 60), five=coverage(times, last, 300))


def run(interval=60):
    return [simulate(station, interval) for station in engine.CASES]


def totals(results):
    return dict(stations=len(results), windows=sum(len(s["events"]) for s in results),
                **{k: sum(s[k] for s in results) for k in ("checks", "quiet", "rejected", "clock", "same")})


def compare(results):
    """Apply alternative prompts to the same observations. Count transitions after the opening check."""
    pairs = [(r["station"], a, b) for r in results for a, b in zip(r["events"], r["events"][1:])]
    missed = [name for name, a, b in pairs if a["versions"] == b["versions"] and a["status"] == b["status"]]
    return len(pairs) - len(missed), missed


def table(results):
    lines = ["| Station | Checks | Distinct reviews | Quiet repeats | Clock changes | Same status after change |",
             "|---|---:|---:|---:|---:|---:|"]
    for row in results:
        lines.append(f"| {engine.CASES[row['station']]['name']} | {row['checks']:,} | {len(row['events'])} "
                     f"| {row['quiet']:,} | {row['clock']} | {row['same']} |")
    t = totals(results)
    lines.append(f"| Total | {t['checks']:,} | {t['windows']} | {t['quiet']:,} | {t['clock']} | {t['same']} |")
    return "\n".join(lines)


def local(t):
    # All Maverick checkpoints are on 6 February 2026 (Boston, EST).
    return datetime.fromtimestamp(t, timezone(timedelta(hours=-5))).strftime("%H:%M:%S")


def maverick(events):
    require(len(events) == 5 and [e["status"] for e in events] ==
            ["limited", "loop", "unknown", "unknown", "updated"], "Recheck the Maverick sequence")
    rows = ["| Boston time | 695483 · lift 965 | 695484 · lift 966 | Status |",
            "|---|---|---|---|"]
    for event in events:
        states = event["alerts"]
        rows.append(f"| {local(event['at'])} | {states['695483']} | {states.get('695484', 'unpublished')} "
                    f"| {event['status']} |")
    return "\n".join(rows)


def verify(results, report):
    t = totals(results)
    seen, missed = compare(results)
    require(missed == ["wonderland", "assembly"], "Reassess the combined baseline")
    sample, = [r for r in results if r["station"] == "maverick"]
    events = sample["events"]
    timeline = maverick(events)
    delay = events[-1]["at"] - events[-2]["at"]
    require(events[-2]["versions"]["695483"] == events[-2]["at"] and
            events[-1]["versions"]["695484"] == events[-1]["at"] and
            events[-1]["lines"] == events[-2]["lines"] == events[-3]["lines"],
            "Recheck the staggered revision and affected lines")
    require(sample["minute"] == (4, 5) and 0 < delay < 60, "Check the short polling example")
    for term in (table(results), timeline, f"{delay} seconds", f"{delay} of 60",
                 f"{seen} of {t['rejected']} transitions", f"{t['quiet']:,} repeats",
                 f"{t['rejected']} stale saves", f"{t['clock']} changes came from time alone",
                 f"{t['same']} changes kept the same status"):
        require(term in report, "Update the watch report for " + term.splitlines()[0])
    return dict(t, delay=delay)


def practice(ask=input, write=print):
    """Let a judge save an actual local decision and reconnect between checks."""
    station = "maverick"
    at = engine.CASES[station]["times"][1]
    write("Boston | Maverick | February 6, 2026 | Local practice only")
    write("These are historical alerts and a fictional draft. Nothing is published.")
    with tempfile.TemporaryDirectory(prefix="detour-practice-") as folder:
        path = Path(folder) / "watch.sqlite"
        with closing(LocalWatch(path)) as watch:
            initial = watch.check(station, at)
        expiry = initial["next_review"]["at"]
        changes = sorted({r["modified"] for r in records(station)
                          if expiry < r["modified"] <= engine.CASES[station]["times"][-1]})
        previous = []
        prior_version = None
        for now in [at, expiry-1, expiry, *changes]:
            # Reopen SQLite each time. The exercise never touches the user's desk.
            with closing(LocalWatch(path)) as watch:
                state = watch.check(station, now)
                write(f"\n{local(now)} | {state['status']} | " + ("reviewed" if state["checked"] else "needs review"))
                write("   " + state["title"] + ". " + state["why"])
                shuttles = [str(n["id"]) for n in state["notices"] if "a shuttle bus is available" in n["text"].lower()]
                if shuttles:
                    write("   Wood Island shuttle wording in " + ", ".join(sorted(shuttles)) + ". Verify before reuse.")
                changes_now = revisions.queue(previous, state["notices"])
                write("   " + (", ".join(f"{r['id']} {'/'.join(r['fields'])}" for r in changes_now)
                               or "Same evidence. The time of observation alone does not reopen the review."))
                for row in state["drafts"]:
                    if row["action"] != "unchanged":
                        write(f"   {row['action'].upper()} {row['id']} | {row['text']}")
                if prior_version and state["changed"]:
                    try:
                        watch.check(station, now, {"checked": True, "version": prior_version})
                    except ValueError as exc:
                        require("Evidence changed" in str(exc), "Unexpected rejection")
                        write("   Test of an earlier version rejected. Check the new evidence.")
                    else:
                        raise ValueError("A stale review cleared the warning")
                if state["changed"] or now == at:
                    while True:
                        choice = ask("Mark this version reviewed? [y] Yes / [Enter] leave open / [q] quit ").strip().lower()
                        if choice == "q":
                            return
                        if choice in ("y", "yes", "", "n", "no"):
                            break
                    if choice.startswith("y"):
                        saved = watch.check(station, now, dict(checked=True, version=state["version"]))
                        require(saved["checked"] and compact(saved) == compact(state), "Check the saved mark")
                        write("   Mark saved. All draft actions stay in place.")
                previous, prior_version = state["notices"], state["version"]
    write("Practice ended. The temporary review database was removed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--practice", action="store_true", help="mark the Maverick draft in a temporary SQLite desk")
    parser.add_argument("--archive", type=Path, help="optionally compare with the pinned LAMP Parquet source")
    args = parser.parse_args()
    if args.archive:
        ids, versions = original(args.archive)
        print(f"Source histories matched | {ids} alerts | {versions} versions")
    if args.practice:
        try:
            practice()
        except EOFError:
            print("Practice closed. No more decisions entered.")
        return
    results = run()
    t = verify(results, REPORT.read_text(encoding="utf-8"))
    print(table(results))
    print(maverick(next(r["events"] for r in results if r["station"] == "maverick")))
    seen, missed = compare(results)
    print(f"Publication or status change | {seen} of {t['rejected']} transitions | missed " + ", ".join(missed))
    print(f"{t['rejected']} stale saves rejected | {t['delay']} seconds between revisions")
    print("Selected historical examples. Simulated checks, no live requests. Try --practice.")


if __name__ == "__main__":
    main()
