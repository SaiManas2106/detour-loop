"""Independent, offline screen for overlapping references in MassDOT LAMP.

This counts text patterns, not passengers, confirmed incidents or app accuracy.
Run with Python 3.11+ and DuckDB. See docs/incidence.md for interpretation.
"""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

import duckdb


def epoch(day: str) -> int:
    return int(datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())


def utc(t: int) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# Singular IDs in headings identify the closed facility. In the description,
# keep groups such as "Elevators 702 or 703" as references, never as proof
# that all members are required.
HEAD_ID = re.compile(r"\belevator\s+#?(\d+)\b", re.I)
REF_GROUP = re.compile(
    r"\belevators?\s+(#?\d+\b(?:\s*(?:[,/]\s*(?:(?:and|or)\s+)?|(?:and|or)\s+)#?\d+\b)*)",
    re.I,
)


def mentioned(text: str) -> set[str]:
    return {n for group in REF_GROUP.findall(text) for n in re.findall(r"\d+", group)}


@dataclass(frozen=True)
class Span:
    alert: int
    facility: str
    start: int
    end: int
    modified: int
    explicit_end: bool
    refs: frozenset[str]


SQL = """
WITH cohort AS (
    SELECT DISTINCT id FROM read_parquet($file)
    WHERE created_timestamp >= $start AND created_timestamp < $stop
      AND last_modified_timestamp < $stop AND effect_detail = 'ELEVATOR_CLOSURE'
)
SELECT id, last_modified_timestamp, effect_detail, closed_timestamp,
       "active_period.start_timestamp", "active_period.end_timestamp",
       "informed_entity.facility_id", "header_text.translation.text",
       "description_text.translation.text", count(*)
FROM read_parquet($file) SEMI JOIN cohort USING(id)
WHERE last_modified_timestamp < $stop
GROUP BY ALL
ORDER BY id, last_modified_timestamp
"""


def collect(path: Path, start: int, stop: int) -> tuple[dict, list[Span]]:
    # Keep every change before the cut, including closure messages with no
    # period. Dropping those first would resurrect superseded instructions.
    by_id = defaultdict(lambda: defaultdict(list))
    counts = dict(source_rows=0, alerts=0, revisions=0, ambiguous_revisions=0,
                  alerts_with_any_end=0, revisions_skipped_identity=0)
    with duckdb.connect(":memory:", config={"threads": 4, "memory_limit": "1GB"}) as con:
        rows = con.execute(SQL, {"file": str(path), "start": start, "stop": stop}).fetchall()
    for alert, modified, *revision, multiplicity in rows:
        counts["source_rows"] += multiplicity
        by_id[alert][modified].append(revision)
    counts["alerts"] = len(by_id)
    spans = []
    for alert, versions in by_id.items():
        times = sorted(versions)
        counts["revisions"] += len(times)
        has_end = False
        for index, modified in enumerate(times):
            # Reject nonidentical rows at one timestamp rather than picking a
            # facility, period or wording arbitrarily.
            if len(versions[modified]) != 1:
                counts["ambiguous_revisions"] += 1
                continue
            effect, closed, onset, until, facility, header, text = versions[modified][0]
            if effect != "ELEVATOR_CLOSURE":
                continue
            has_end |= until is not None
            match = HEAD_ID.search(header or "")
            if not match or match[1] != facility:
                counts["revisions_skipped_identity"] += 1
                continue
            bounds = [x for x in (closed, until) if x is not None]
            if index + 1 < len(times):
                bounds.append(times[index + 1])
            if onset is None or not bounds:
                continue
            lo, hi = max(start, modified, onset), min(stop, *bounds)
            if lo < hi:
                refs = frozenset(mentioned(text or "") - {facility})
                spans.append(Span(alert, facility, lo, hi, modified, until is not None, refs))
        counts["alerts_with_any_end"] += int(has_end)
    return counts, spans


def screen(spans: list[Span]) -> dict:
    by_lift = defaultdict(list)
    for span in spans:
        by_lift[span.facility].append(span)
    # Count two IDs once even when many revisions match. Keep the longest
    # continuous single-version witness. A later change may end a conflict.
    witnesses = {}
    one_way_or_both = set()
    for left in spans:
        for lift in sorted(left.refs):
            for right in by_lift.get(lift, ()):
                if left.alert == right.alert:
                    continue
                lo, hi = max(left.start, right.start), min(left.end, right.end)
                if lo >= hi:
                    continue
                one_way_or_both.add(tuple(sorted((left.alert, right.alert))))
                if left.alert > right.alert or left.facility not in right.refs:
                    continue
                key = (left.alert, right.alert)
                if key not in witnesses or hi - lo > witnesses[key]["seconds"]:
                    witnesses[key] = {
                        "alerts": list(key),
                        "facilities": [left.facility, right.facility],
                        "revisions_utc": [utc(left.modified), utc(right.modified)],
                        "both_explicit_end": left.explicit_end and right.explicit_end,
                        "start_utc": utc(lo), "end_exclusive_utc": utc(hi), "seconds": hi - lo,
                    }
    found = [witnesses[k] for k in sorted(witnesses)]
    return dict(
        eligible_alerts=len({r.alert for r in spans}),
        eligible_version_intervals=len(spans),
        referencing_alerts=len({r.alert for r in spans if r.refs}),
        overlapping_pairs_at_least_one_reference=len(one_way_or_both),
        reciprocal_pairs=len(found),
        unique_alerts_in_reciprocal_pairs=len({a for k in witnesses for a in k}),
        unique_facility_pairs=len({tuple(sorted(x["facilities"])) for x in found}),
        reciprocal_pairs_at_least_10_min=sum(x["seconds"] >= 600 for x in found),
        reciprocal_pairs_at_least_60_min=sum(x["seconds"] >= 3600 for x in found),
        witnesses=found,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Local LAMP_RT_ALERTS.parquet file")
    parser.add_argument("--start", type=epoch, default="2026-01-01", help="UTC date YYYY-MM-DD")
    parser.add_argument("--stop", type=epoch, default="2026-12-28", help="Exclusive UTC date")
    parser.add_argument("--output", type=Path, help="Optional JSON path. Defaults to stdout.")
    opts = parser.parse_args()
    if not opts.archive.is_file() or opts.start >= opts.stop:
        parser.error("Supply a local file and an increasing date range.")
    if opts.output and opts.output.resolve() == opts.archive.resolve():
        parser.error("Output must be separate from the source archive.")
    with opts.archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    counts, spans = collect(opts.archive, opts.start, opts.stop)
    report = dict(
        provider="MassDOT via MBTA LAMP",
        url="https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet",
        sha256=digest, bytes=opts.archive.stat().st_size,
        start_utc=utc(opts.start), stop_exclusive_utc=utc(opts.stop),
        interpretation="Screening candidates only. See docs/incidence.md for exclusions and caveats.",
        cohort=counts,
        explicit_end=screen([s for s in spans if s.explicit_end]),
        bounded_open_included=screen(spans),
    )
    out = json.dumps(report, indent=2) + "\n"
    if opts.output:
        opts.output.write_text(out, encoding="utf-8", newline="\n")
    else:
        print(out, end="")


if __name__ == "__main__":
    main()
