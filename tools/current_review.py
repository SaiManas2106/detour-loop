"""Reopen reviews after a revision. Uses the pinned historical timing data only."""
import argparse
from heapq import heappop, heappush
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import recheck, review_capacity

OUTPUT = ROOT / "data" / "current-review.json"
BUDGETS = (300, 60, 600)


def triggers(parts, period, offset, lag):
    """First poll in each version suffices. Late events wake a fresh read."""
    for s in parts:
        if period:
            tick = s["start"] + (offset - s["start"]) % period
            if tick < s["end"]:
                yield tick
        elif s["published"] or s["clock"]:
            yield s["start"] + lag


def replay(pairs, seconds, *, period=0, offset=0, lag=0, once=False):
    """One pending request per pair. All confirmations use current source versions."""
    if (any(type(x) is not int or x < 0 for x in (seconds, period, offset, lag))
            or offset >= max(1, period) or (lag and period)):
        raise ValueError("Invalid clock settings")
    pending, state, logs = [], {}, {}
    for pair in pairs:
        recheck.check(pair)
        key = tuple(pair["ids"])
        parts = pair["segments"]
        if key in state or not all(s["desk"] for s in parts):
            raise ValueError("Expected distinct continuously flagged pairs")
        wake = list(triggers(parts, period, offset, lag))
        state[key] = parts, wake
        logs[key] = []
        if wake:
            heappush(pending, (wake[0], key))

    free = 0
    while pending:
        ready, key = heappop(pending)
        parts, wake = state[key]
        start = max(ready, free)
        if start >= parts[-1]["end"]:
            continue
        v = next(i for i, s in enumerate(parts) if start < s["end"])
        free = start + seconds
        valid = free < parts[v]["end"]
        logs[key].append(dict(ready=ready, start=start, end=free, version=v, valid=valid))
        if not valid:
            # At confirmation any revisions while busy coalesce into one fresh request.
            if free < parts[-1]["end"]:
                heappush(pending, (free, key))
        elif not once:
            # Skip redundant wakes for the just-reviewed version. No job is scheduled
            # at its expiry unless an actual event or poll wakes the editor.
            following = next((t for t in wake if t >= parts[v]["end"]), None)
            if following is not None:
                heappush(pending, (following, key))
    return logs


def measure(pairs, logs):
    rows = []
    for pair in pairs:
        parts = pair["segments"]
        attempts = logs[tuple(pair["ids"])]
        done = [None] * len(parts)
        for a in attempts:
            if a["valid"]:
                i = a["version"]
                if done[i] is not None or not parts[i]["start"] <= a["end"] < parts[i]["end"]:
                    raise ValueError("Duplicate or stale confirmation")
                done[i] = a["end"]
        reviewed = sum(s["end"] - t for s, t in zip(parts, done) if t is not None)
        rows.append(dict(ids=pair["ids"], confirmed=done, reviewed=reviewed,
                         lifetime=parts[-1]["end"] - parts[0]["start"]))
    attempts = [a for group in logs.values() for a in group]
    stats = dict(
        mean_percent=round(100 * sum(r["reviewed"] / r["lifetime"] for r in rows) / len(rows), 6),
        reviewed_seconds=sum(r["reviewed"] for r in rows),
        total_seconds=sum(r["lifetime"] for r in rows),
        versions=sum(len(r["confirmed"]) for r in rows),
        finished=sum(a["valid"] for a in attempts),
        ever=sum(r["reviewed"] > 0 for r in rows),
        last=sum(r["confirmed"][-1] is not None for r in rows),
        attempts=len(attempts),
        invalid_seconds=sum(a["end"] - a["start"] for a in attempts if not a["valid"]),
        work_seconds=sum(a["end"] - a["start"] for a in attempts))
    return stats, rows


def components(pairs):
    """Transitively group pairs that could share source updates."""
    groups = []
    for pair in pairs:
        group = set(pair["ids"])
        disjoint = []
        for prior in groups:
            if prior & group:
                group.update(prior)
            else:
                disjoint.append(prior)
        groups = disjoint + [group]
    return sorted(sorted(ids) for ids in groups)


def compare(pairs, seconds):
    def score(subset, **kw):
        return measure(subset, replay(subset, seconds, **kw))

    stats, details = {}, {}
    for name, options in (("first", {"once": True}), ("events", {}),
                          ("5min", {"period": 300}), ("hour", {"period": 3600}),
                          ("lag30", {"lag": 30}), ("lag120", {"lag": 120})):
        stats[name], rows = score(pairs, **options)
        if seconds == 300:
            details[name] = rows
    offsets = {name: [score(pairs, period=period, offset=m)[0]["mean_percent"]
                      for m in range(0, period, 60)]
               for name, period in (("5min", 300), ("hour", 3600))}
    leave_out = []
    for ids in components(pairs):
        keep = [r for r in pairs if r["ids"][0] not in ids]
        if keep:
            events = score(keep)[0]["mean_percent"]
            polling = score(keep, period=300)[0]["mean_percent"]
            leave_out.append(dict(removed=ids, difference_pp=round(events - polling, 6)))
    return dict(policies=stats, offsets=offsets, omitted_groups=leave_out, confirmations=details)


def study():
    result = {}
    for name, pairs in review_capacity.cohorts().items():
        result[name] = {}
        for seconds in BUDGETS:
            first = replay(pairs, seconds, once=True)
            original = review_capacity.simulate(pairs, seconds, "starts")
            if any(row["attempts"] != first[tuple(row["ids"])] for row in original):
                raise ValueError("First decision differs from the earlier replay")
            result[name][str(seconds)] = compare(pairs, seconds)
    return dict(source_sha256=review_capacity.SOURCE, results=result)


def chart(report):
    """Single self-contained GitHub figure. Labels are derived from the same saved scores."""
    runs = report["results"]["all"]["300"]
    stats = runs["policies"]
    pairs = len(runs["confirmations"]["events"])
    ink, gray, teal, purple = "#12313b", "#435c6a", "#006e5b", "#4953a3"
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="580" viewBox="0 0 1040 580" '
        'role="img" aria-labelledby="tit desc">',
        '<title id="tit">How much of each conflict had a current decision?</title>',
        '<desc id="desc">Mean fraction of each overlap after confirmation while both source versions '
        'still held. Totals include time spent on invalidated attempts.</desc>',
        '<rect width="1040" height="580" rx="18" fill="#f3f7f8"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
    ]

    def label(x, y, value, size=19, color=ink, bold=False, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" '
                   f'font-size="{size}" font-weight="{700 if bold else 400}">{value}</text>')

    label(38, 42, "DETOUR LOOP    /    HISTORICAL SIMULATION", 16, teal, True)
    label(38, 87, "How long did editors have a current decision?", 35, ink, True)
    label(38, 121, f"{pairs} Boston notice pairs   ·   One editor   ·   Five minutes per attempt   ·   Equal weight per pair",
          20, gray)
    for x, name in [(38, "When to check"), (311, "Mean share of time reviewed"), (741, "Review time"), (892, "Last version")]:
        label(x, 176, name, 17, gray, True)
    for n, (key, name) in enumerate([("events", "Alerts + scheduled starts"), ("lag30", "With a 30 sec delay"),
                                    ("lag120", "With a 2 min delay"), ("5min", "Every 5 min"), ("hour", "On the hour")]):
        y = 216 + n * 59
        color = teal if n < 3 else purple
        s = stats[key]
        label(38, y, name, 19, color, n in (0, 3))
        for width, fill in [(315, "#dce6ea"), (3.15*s["mean_percent"], color)]:
            svg.append(f'<rect x="311" y="{y-17}" rx="5" width="{width:.2f}" height="21" fill="{fill}"/>')
        label(707, y, f'{s["mean_percent"]:.1f}%', 21, ink, True, "end")
        label(835, y, f'{s["work_seconds"]//60} min', 19, ink, False, "end")
        label(970, y, f'{s["last"]} / {pairs}', 19, ink, False, "end")
    svg.append('<path d="M38 483H1002" stroke="#bccfd5"/>')
    label(38, 517, "Credit starts when the review finishes and stops at the next change to either notice.", 20, ink, True)
    label(38, 551, "Source data from MassDOT via MBTA LAMP. Review times are assumptions. Polling is clock-aligned.",
          18, gray)
    svg.append("</g></svg>")
    return "\n".join(svg) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="Save a first reading once")
    args = parser.parse_args()
    saved = study()
    figure = ROOT / "docs" / "current-review.svg"
    if args.record:
        with OUTPUT.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(saved, f, ensure_ascii=False, indent=2)
            f.write("\n")
        with figure.open("x", encoding="utf-8", newline="\n") as f:
            f.write(chart(saved))
    if figure.read_text(encoding="utf-8") != chart(saved):
        raise ValueError("Figure differs from continuous review results")
    if json.loads(OUTPUT.read_bytes()) != saved:
        raise ValueError("Continuous review results changed")
    for cohort, budgets in saved["results"].items():
        print(cohort, "mean time reviewed per pair (%)",
              {k: round(v["mean_percent"], 2) for k, v in budgets["300"]["policies"].items()})


if __name__ == "__main__":
    main()
