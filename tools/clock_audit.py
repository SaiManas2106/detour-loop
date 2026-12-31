"""Audit review reminders against independent SQL transitions, using reduced Boston records."""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from review_clock import ReviewClock
from tools import attention

audit = attention.audit
REPORT = ROOT / "docs" / "review-clock.md"
LOCK = {
    2021: "143e5e672659ff1c2ba18114abf9fdcb549ed3dd4f6da223f13a1e7632a338e2",
    2022: "3bfe12fcbdda29c15a87470a673b170356344c71ed37a6b77ab7d3c5c1e54ca0",
    2023: "ae12dc13e26b338b74ae60698e0c72f61109e6718c6410565d6888a056dcc3cb",
    2024: "cdcb52f8860e6a9b146f6446a26b4685b67797626c6e2ee4e8c988d3d8092910",
    2025: "be9eb090cb2d807ef5c68ac22b796e400af3e1449340ce371ccd662360bfaf40",
    2026: "56b18e41bb294c81ab42ab9dcd65ab698f2410826fd82e4671918e046709a52f",
}
HORIZONS = (5, 15, 60)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def bounds(year):
    first = datetime(year, 1, 1, tzinfo=timezone.utc)
    stop = datetime(year, 12, 28, tzinfo=timezone.utc) if year == 2026 else first.replace(year=year+1)
    return int(first.timestamp()), int(stop.timestamp())


def cohort(year, archive=None):
    filename = attention.YEARS[year][0] if year in attention.YEARS else f"clock/{year}.json"
    raw = (audit.DATA / filename).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == LOCK[year], "Check timing inputs for " + str(year))
    data = json.loads(raw)
    data.pop("prior", None)  # Novelty of ID is irrelevant to a timing test.
    require(data["archive"] == json.loads((audit.DATA / "incidence.json").read_bytes())["sha256"]
            and len(data["rows"]) + len(data["excluded"]) == data["total"], "Changed archive or cohort")
    if archive:
        other = audit.extract(archive, *bounds(year))
        other.pop("prior")
        require(json.loads(json.dumps(other)) == data, "Source or selection changed")
    return data


def prepare(rows, first, stop):
    """Set uncancelled reminders independently, without using the desk's clock code."""
    batches = defaultdict(list)
    reminders = {}
    for key, series in rows.items():
        previous = first - 1
        for t, closed, start, end, lift, header, body in series:
            require(previous < t < stop and (closed is None or closed <= t), "Unexpected publication order")
            previous = t
            batches[t].append(dict(id=key, modified=t, closed=closed, start=start, end=end,
                                   lift=lift, header=header, text=body))
            if closed is not None or start is None or (end is not None and end <= start):
                continue
            for due in (start, end):
                if due is not None and t < due < stop:
                    reminders.setdefault((key, due), t)
    return batches, reminders


def reference(rows, first, stop):
    """Every field of every task is reconstructed without calling the queue."""
    events = {}
    for r in audit.oracle(rows, first, stop):
        if r["pub"] is None:
            continue
        fields = audit.expected_fields(r)
        if not fields:
            continue
        origin = "source" if r["pub"] != r["prev"] else "clock"
        task = ("read" if r["prev"] is None or r["wording"] else
                "timing" if r["window_change"] or r["withdrawal"] or r["state_change"] else "log")
        key = r["id"], r["at"]
        require(key not in events, "Two expected tasks at the same instant")
        events[key] = dict(id=r["id"], at=r["at"], lift=r["lift"], previous=r["ps"], state=r["status"],
                           trigger=origin, task=task, fields=fields)
    return events


def replay(batches, stop):
    """No clock is given the time or contents of the next publication in advance."""
    clock = ReviewClock()
    events = {}

    def record(items):
        for item in items:
            key = item["id"], item["at"]
            require(key not in events, "Duplicate review task")
            events[key] = item

    for at in sorted(batches):
        record(clock.advance(at, batches[at]))
    if (stop - 1) not in batches:
        record(clock.advance(stop - 1))
    require(clock.next_due() is None or clock.next_due() >= stop, "Unprocessed clock event")
    return events


def compare(actual, expected):
    if actual != expected:
        first = next(k for k in sorted(actual.keys() | expected.keys()) if actual.get(k) != expected.get(k))
        raise ValueError(f"Different clock decision at {first}: {actual.get(first)} versus {expected.get(first)}")


def window(at, following, stop, minutes):
    edge = at + minutes * 60
    if following is not None and following <= edge:
        return "changed"
    return "censored" if stop <= edge else "quiet"


def measure(data, first, stop):
    rows = data["rows"]
    batches, reminders = prepare(rows, first, stop)
    events = replay(batches, stop)
    compare(events, reference(rows, first, stop))
    times = defaultdict(list)
    for key, t in sorted(events):
        times[key].append(t)
    pubs = {k for k, item in events.items() if item["trigger"] == "source"}
    clocks = events.keys() - pubs
    require(pubs == {(r["id"], t) for t, batch in batches.items() for r in batch}, "Omitted publication")
    require(clocks <= reminders.keys(), "Fixed reminders missed a clock transition")
    stale = reminders.keys() - events.keys()
    tied = reminders.keys() & pubs
    starts = {k for k in clocks if events[k]["previous"] == "scheduled"}
    ends = {k for k in clocks if events[k]["state"] == "elapsed"}
    require(starts | ends == clocks and not starts & ends, "Unexpected time transition")
    counts = Counter(ids=len(rows), excluded=len(data["excluded"]), publications=len(pubs), tasks=len(events),
                     clock=len(clocks), affected=len({k for k, _ in clocks}), starts=len(starts), ends=len(ends),
                     stale=len(stale), tied=len(tied), fixed=len(reminders))
    for minutes in HORIZONS:
        for result in ("quiet", "changed", "censored"):
            counts[f"{result}{minutes}"] = 0
    examples = {}
    for key, at in sorted(clocks | stale, key=lambda k: (k[1], k[0])):
        idx = bisect_right(times[key], at)
        following = times[key][idx] if idx < len(times[key]) else None
        if (key, at) in clocks:
            for minutes in HORIZONS:
                counts[window(at, following, stop, minutes) + str(minutes)] += 1
            label = "start" if (key, at) in starts else "end"
        else:
            label = "obsolete"
        if label not in examples:
            last = max(x[0] for x in rows[key] if x[0] <= at)
            examples[label] = dict(alert=key, lift=rows[key][0][4], first_set=reminders[key, at], latest=last,
                                   due=at, state=events[key, times[key][idx-1]]["state"], following=following)
    require(counts["fixed"] == counts["clock"] + counts["tied"] + counts["stale"], "Lost a reminder")
    return dict(counts=dict(counts), examples=examples)


def build(archive=None):
    years, total, used = {}, Counter(), set()
    known = json.loads(attention.DEST.read_bytes())
    for year in LOCK:
        data = cohort(year, archive)
        require(not used.intersection(data["rows"]), "Repeated alert ID across years")
        used.update(data["rows"])
        years[year] = measure(data, *bounds(year))
        n = years[year]["counts"]
        if year in attention.YEARS:
            earlier = known[str(year)]["counts"]
            require((n["tasks"], n["clock"], n["ends"]) == (earlier["events"], earlier["clock"], earlier["expiry"]),
                    "Earlier source comparison changed")
        total.update(n)
    return dict(years=years, total=dict(total))


def duration(seconds):
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    return f"{hours} h {minutes:02} min {seconds:02} s"


def stamp(at):
    return datetime.fromtimestamp(at, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def maverick():
    """Reconcile the demo timestamps with the archive. Use UTC-5 on this February morning."""
    import desk
    rows = cohort(2026)["rows"]
    keys = ("695483", "695484")
    estimates, updates = [], []
    for key in keys:
        visible = [r for r in desk.ADVISORIES if r["id"] == key]
        require([[r[f] for f in ("modified", "closed", "start", "end", "lift")] for r in visible]
                == [row[:5] for row in rows[key]], "Maverick source mismatch")
        require(visible[0]["certainty"] == "ESTIMATED" and "shuttle" in visible[1]["text"].lower(),
                "Review the selected wording")
        estimates.append(visible[0]["end"])
        updates.append(visible[1]["modified"])
    first, both, check, final = desk.engine.CASES["maverick"]["times"]
    require(rows[keys[0]][0][0] <= first < rows[keys[1]][0][0] <= both < min(estimates) and
            len(set(estimates)) == 1 and estimates[0] < check < min(updates) <= max(updates) <= final
            and all(stamp(t).startswith("2026-02-06") for t in (first, final)), "Maverick geometry changed")
    return dict(both=both, due=estimates[0], check=check, update=min(updates), final=final,
                delay=min(updates)-estimates[0])


def boston(t):
    return stamp(t - 5 * 3600).split()[1]


def graphic():
    m = maverick()
    x = lambda name: round(64 + 948*(m[name]-m["both"])/(m["update"]-m["both"]))
    start, boundary, check, update = (x(f) for f in ("both", "due", "check", "update"))
    caption = duration(m["delay"])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="344" viewBox="0 0 1080 344" role="img" aria-labelledby="title description">
<title id="title">Maverick station, February 6, 2026</title>
<desc id="description">After both estimates expired, {caption} passed before the first revised notice. At 08:00 the editor still had no confirmation of service.</desc>
<rect width="1080" height="344" rx="18" fill="#102b40"/>
<g font-family="Segoe UI,Arial,sans-serif" fill="#ffffff">
<text x="54" y="46" font-size="17" font-weight="bold" letter-spacing="2" fill="#a5e1d7">MAVERICK   /   BOSTON LOCAL TIME   /   6 FEB 2026</text>
<text x="54" y="91" font-size="32" font-weight="bold">Both estimates expired. No update for {caption}.</text>
<path d="M {start} 183 H {boundary}" stroke="#b7cbd8" stroke-width="7"/>
<path d="M {boundary} 183 H {update}" stroke="#ffbf88" stroke-width="7"/>
<path d="M {boundary} 162 V 204 M {update} 162 V 204" stroke="#ffbf88" stroke-width="4"/>
<circle cx="{start}" cy="183" r="10" fill="#fff"/>
<circle cx="{check}" cy="183" r="11" fill="#102b40" stroke="#fff" stroke-width="5"/>
<g font-size="22" font-weight="bold">
<text x="{start-10}" y="150">{boston(m['both'])}</text>
<text x="{boundary}" text-anchor="middle" y="150" fill="#ffbf88">{boston(m['due'])}</text>
<text x="{check}" text-anchor="middle" y="150">{boston(m['check'])}</text>
<text x="{update+10}" text-anchor="end" y="150" fill="#ffbf88">{boston(m['update'])}</text>
</g>
<g font-size="21">
<text x="{start-10}" y="238">Two lines held</text>
<text x="{boundary}" y="238" text-anchor="middle">Recheck due</text>
<text x="{check}" y="238" text-anchor="middle">Demo check</text>
<text x="{update+10}" y="238" text-anchor="end">First revised notice</text>
</g>
<path d="M54 271 H1022" stroke="#526d80"/>
<text x="54" y="309" font-size="19" fill="#cae0ed">Historical notice times. The gap says nothing about when the lifts returned to service.</text>
</g>
</svg>
"""


FIGURE = REPORT.with_suffix(".svg")


def report(result):
    n = result["total"]
    m = maverick()
    stale = result["years"][2025]["examples"]["obsolete"]
    require(stale["state"] == "withdrawn" and stale["latest"] < stale["due"], "Check the withdrawal example")
    elapsed = stale["due"] - stale["latest"]
    lines = ["# What should the editor check when the feed goes quiet?", "",
             "[Open the Boston demo](https://saimanas2106.github.io/detour-loop/demo/#boston) · [Plan fixed before scoring](https://github.com/SaiManas2106/detour-loop/commit/3887466) · [Queue](../review_clock.py) · [Independent check](../tools/clock_audit.py)", "",
             "![The first revised notice arrived more than three hours after both estimates expired.](review-clock.svg)", "",
             f"At Maverick, both estimates ended at **{boston(m['due'])}**. The first revised notice appeared at **{boston(m['update'])}**. Waiting for either notice to change leaves **{duration(m['delay'])}** between the review deadline and the first new wording. At 08:00 the editor still has to verify both directions.", "",
             "The times above are Boston local time on February 6, 2026. Alerts 695483 and 695484 are the same ones in the demo. The four demo times are observations. They differ from the times when the operator modified each alert. The earlier review time is calculated offline. There is no record of an editor receiving a notification.", "",
             "## Why cancel reminders?", "",
             f"Consider alert **{stale['alert']}** for lift **{stale['lift']}**. An update at {stamp(stale['first_set'])} UTC implied a check at {stamp(stale['due'])} UTC. The notice was withdrawn at {stamp(stale['latest'])} UTC. That is {elapsed//60} minutes and {elapsed%60} seconds before the planned check. Review the withdrawal. Cancel the old reminder. A withdrawal cannot confirm a working lift.", "",
             f"Across {n['ids']:,} Boston alerts, each comparison keeps every one of the {n['publications']:,} publication events. The table counts only additional checks. Repeated reminders for the same alert and second count once.", "",
             "| Policy | Checks when time changed the notice state | Obsolete prompts |",
             "|---|---:|---:|",
             "| React only to source updates | 0 | 0 |",
             f"| Keep every announced reminder | {n['clock']:,} | {n['stale']:,} |",
             f"| Recompute the next check on each update | {n['clock']:,} | 0 |", "",
             f"Of {n['fixed']:,} distinct reminders, {n['tied']} coincided with updates. We merged those into the updates before counting additional prompts. The other {n['fixed']-n['tied']:,} consisted of {n['clock']} checks triggered by time alone and {n['stale']} obsolete reminders. A scheduler with the same cancellation rules should tie this result.", "",
             f"The queue retained **{n['starts']} starts and {n['ends']} end times** across {n['affected']} distinct alerts. After {n['quiet60']} of these {n['clock']} checks, the same alert had no other recorded change for over an hour. This measures a gap in information. It cannot establish an outage duration, human time savings or improved passenger outcomes.", "",
             "## What changed across the years?", "",
             "| Year | Eligible IDs | Excluded | Updates | Starts | Ends | Obsolete | Merged | Over 5 min | Over 15 min | Over 60 min |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    fields = ("ids", "excluded", "publications", "starts", "ends", "stale", "tied", "quiet5", "quiet15", "quiet60")
    for year, row in [*((y, v["counts"]) for y, v in result["years"].items()), ("Total", n)]:
        lines.append("| " + str(year) + " | " + " | ".join(f"{row[k]:,}" for k in fields) + " |")
    lines += ["", "Each time column counts changes triggered by the clock with no subsequent event on the same alert through the stated horizon. Counts overlap. An update or time change exactly at the horizon ends the gap. If the year ends first the gap is unresolved and excluded from confirmed counts.", ""]
    for h in HORIZONS:
        lines.append(f"* {h} minutes · {n[f'quiet{h}']} still quiet, {n[f'changed{h}']} changed, {n[f'censored{h}']} unresolved.")
    lines += ["", "## Verify the evidence", "",
              f"Run `python -B tools/clock_audit.py`. The current queue produced {n['tasks']:,} tasks. A separate SQLite query reconstructed the same alert, lift, second, trigger, prior state, new state, reasons and task in every case. The replay includes the {result['years'][2021]['counts']['clock'] + result['years'][2022]['counts']['clock']} clock changes from the earlier [two-year study](attention.md). Do not add them again.", "",
              "Use `--alert 695483` to see the history of the first Maverick alert or `--alert 620448` to inspect the withdrawn example. These inspection times are UTC. With the original pinned Parquet and DuckDB, add `--archive PATH` to rebuild all six cohorts. The standard verification is offline and requires only Python 3.11 or later.", "",
              "Data provided by MassDOT through [MBTA LAMP](https://performancedata.mbta.com/). [Archive digest and terms](incidence.md) · [Selection and SQL](../tools/revision_audit.py) · [2021](../data/attention-2021.json) · [2022](../data/revision-census.json) · [2023–26](../data/clock)", "",
              "Each UTC year includes elevator alerts created within that year. The final cohort stops before December 28, 2026. Older ongoing notices and revisions beyond the cutoff are excluded. We omit ambiguous same-second versions and uncertain lift identities. The data rows contain publication, withdrawal, start, end, lift and two within-alert equality codes for heading and description. Publication uses the recorded modification time as a proxy. All withdrawals in the sample were visible by publication of the corresponding version.", "",
              "This is a historical comparison at one familiar operator. The caller advances the clock. It does not poll a service or send messages. The private Sprite supplied the separate five-station demonstration. This six-period queue test ran locally. It does not evaluate unseen-agency extraction.", "",
              "## Try a local stream", "",
              "Run `python -B review_clock.py --stdin`. Enter one JSON object per line, with all simultaneous updates together. The example uses fictional UTC seconds and two lifts. No notice text is returned.", "",
              "```jsonl",
              '{"at":100,"notices":[{"id":"a","lift":"71","modified":100,"start":99,"end":150},{"id":"b","lift":"72","modified":100,"start":99,"end":150}]}',
              '{"at":130,"notices":[{"id":"b","lift":"72","modified":130,"closed":130}]}',
              '{"at":150}', "```", "",
              "At 130, review the withdrawal of b. At 150, only a requires a time check. To restart, replay the ordered inputs. Send complete versions for one operator, using whole seconds and one stable alert ID per source. Only include a withdrawal once observed. Missing or invalid time windows need manual verification. The program writes no files.", ""]
    return "\n".join(lines)


def inspect_alert(key):
    for year in LOCK:
        data = cohort(year)
        if key in data["rows"]:
            batches, reminders = prepare({key: data["rows"][key]}, *bounds(year))
            events = replay(batches, bounds(year)[1])
            for pair in sorted(events.keys() | reminders.keys()):
                row = events.get(pair)
                detail = (f"{row['trigger']} / {row['state']} / {row['task']}" if row else "obsolete reminder skipped")
                print(key, stamp(pair[1]), "UTC", detail)
            return
    raise ValueError("No matching eligible alert")


def verified_data(archive=None):
    data = build(archive)
    require(report(data) == REPORT.read_text(encoding="utf-8"), "Clock report changed")
    require(graphic() == FIGURE.read_text(encoding="utf-8"), "Timing illustration changed")
    return data


def verified(archive=None):
    return verified_data(archive)["total"]


def demo(data):
    """Keep local timing measures out of the recorded Sprite observations."""
    fields = ("ids", "publications", "starts", "ends", "clock", "stale", "tied", "fixed", "quiet60")
    periods = {"all": data["total"], **{str(y): trial["counts"] for y, trial in data["years"].items()}}
    for stats in periods.values():
        require(stats["starts"] + stats["ends"] == stats["clock"] and
                stats["fixed"] - stats["tied"] == stats["clock"] + stats["stale"], "Check reminder totals")
    for key in fields:
        require(sum(p[key] for name, p in periods.items() if name != "all") == periods["all"][key],
                "Check period totals")
    return dict(incident=maverick(), periods={name: {k: row[k] for k in fields} for name, row in periods.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--alert", help="Print all timed decisions for one public alert ID in UTC")
    args = parser.parse_args()
    print(json.dumps(verified(args.archive), sort_keys=True))
    if args.alert:
        inspect_alert(args.alert)


if __name__ == "__main__":
    main()
