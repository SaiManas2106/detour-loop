"""Which unchanged directions would a new publication make worth checking?

Free offline replay from reduced records. Pass --archive for the original
titles and descriptions, the frozen reader and an independent number index.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import engine
from tools import clock_audit as ca
from tools.clock_audit import require

FIRST = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp())
STOP = ca.bounds(2026)[1]
SOURCE = ROOT / "data/editor/late-2026.json"
DIGEST = "86a36c23c78c38bbb606f2a04caca041d6cfc22dfa2cfefa09c3ccd1f08f587c"
REPORT = ROOT / "docs/editor-value.md"


def work(rows, first, stop):
    """Match individual read tasks to an independent, exact text-change rule."""
    batches, _ = ca.prepare(rows, first, stop)
    events = ca.replay(batches, stop)
    expected, baseline = set(), set()
    for key, series in rows.items():
        previous = None
        for t, closed, _, _, _, head, body in series:
            different = previous != (head, body)
            if different:
                expected.add((key, t))
            if different or closed is None:
                baseline.add((key, t))
            previous = head, body
    reads = {key for key, task in events.items() if task["task"] == "read"}
    require(reads == expected, "Review tasks disagree with the independent text diff")
    counts = Counter(t["task"] for t in events.values() if t["trigger"] == "source")
    versions = sum(map(len, rows.values()))
    require(sum(counts.values()) == versions, "Missing source tasks")
    return dict(alerts=len(rows), versions=versions, baseline=len(baseline),
                reads=len(reads), repeat=len(baseline - reads), timing=counts["timing"],
                logs=counts["log"], clock=len(events) - versions)


def numbers(row):
    field = row["text"] if row["text"].strip() else row["header"]
    return sorted(set(re.findall(r"(?<!\w)\d+(?!\w)", field)) - {row["lift"]})


def extract(path, rows):
    """Require the same archive, same creation cohort and exact publication metadata."""
    import duckdb
    from tools import scan_archive

    data = ca.audit.extract(path, FIRST, STOP)
    require(not data["excluded"] and data["rows"] == rows, "Creation cohort differs")
    with duckdb.connect(":memory:", config=dict(threads=3, autoload_known_extensions=False,
                                                autoinstall_known_extensions=False)) as db:
        raw = db.execute(scan_archive.SQL, dict(file=str(path.resolve()), start=FIRST, stop=STOP)).fetchall()
    pub, text, refs = {}, {}, []
    for key, t, _, closed, start, end, lift, header, body, _ in raw:
        key, lift = str(key), str(lift)
        require((key, t) not in pub, "Ambiguous publication")
        pub[key, t] = [closed, start, end, lift]
        if closed is not None:
            continue
        row = dict(lift=lift, header=header or "", text=body or "")
        text[key, t] = row
        targets = sorted({ref["to"] for ref in engine.instructions(row)} - {lift})
        refs.append([key, t, targets, numbers(row)])
    require(pub == {(k, r[0]): r[1:5] for k, series in rows.items() for r in series},
            "Publication mismatch")
    return dict(archive=data["archive"], first=FIRST, stop=STOP, refs=refs), text


def reduced_reader(row, use_headers=True):
    return (dict(to=target) for target in row["targets"])


def interval_check(rows, refs):
    """Audit the online decisions afterwards using publication intervals.

    Unlike the forward replay this can see the next revision. Exclude both
    interval boundaries to avoid counting simultaneous arrivals or edits.
    """
    readings = {(key, t): (targets, digits) for key, t, targets, digits in refs}
    arrivals = defaultdict(list)
    for key, series in rows.items():
        t, closed, _, _, lift, *_ = series[0]
        if closed is None:
            arrivals[lift].append((t, key))
    expected, literal = [], set()
    for key, series in rows.items():
        for i, (start, closed, _, _, lift, *_) in enumerate(series):
            if closed is not None:
                continue
            stop = series[i+1][0] if i+1 < len(series) else STOP
            targets, digits = readings[key, start]
            for other in (set(targets) | set(digits)) - {lift}:
                for t, new in arrivals.get(other, []):
                    if start < t < stop:
                        if other in digits:
                            literal.add((key, new))
                        if other in targets:
                            back = lift in readings[new, t][0]
                            expected.append((t, key, new, lift, other, start, back))
    return sorted(expected), literal


def replay(rows, refs, text=None):
    """Only score an unchanged, open version against a *first* publication.

    For this cohort every non-withdrawal already applies, with no end. Fail
    on a new period shape instead of silently assuming those semantics.
    """
    lookup = {(k, t): (targets, digits) for k, t, targets, digits in refs}
    expected = {(k, r[0]) for k, series in rows.items() for r in series if r[1] is None}
    require(len(lookup) == len(refs) and lookup.keys() == expected, "Incomplete or repeated readings")
    batches, _ = ca.prepare(rows, FIRST, STOP)
    reader = engine.InstructionCache() if text is not None else reduced_reader
    seen, active, links, literal, removed = set(), {}, [], set(), {}
    previous = set()
    for at, batch in sorted(batches.items()):
        changed = {r["id"] for r in batch}
        old = active.keys() - changed
        fresh = changed - seen
        seen.update(changed)
        for row in batch:
            key = row["id"]
            require(row["end"] is None, "Found an explicit end")
            if row["closed"] is not None:
                active.pop(key, None)
                continue
            require(row["start"] is not None and row["start"] <= at, "Expected an immediate start")
            row["targets"], row["digits"] = lookup[key, at]
            if text is not None:
                row.update(text[key, at])
                row["digits"] = numbers(row)
            active[key] = row
        fresh.intersection_update(active)
        result = engine.inspect(list(active.values()), at, reader=reader)
        require(result["status"] == "unknown" and not result["conflicts"],
                "Unbounded notices cannot establish a definite conflict")
        pairs = {(e["source"], e["target"]) for e in result["possible"]}
        for edge in previous - pairs:
            removed.setdefault(edge, at)
        previous = pairs
        # The number comparison uses the same publication stream, independently
        # of the engine's graph. Never count duplicates within a notice.
        for a in sorted(old):
            older = active[a]
            for b in sorted(fresh):
                newer = active[b]
                if newer["lift"] in older["digits"] and newer["lift"] != older["lift"]:
                    literal.add((a, b))
                if (a, b) in pairs:
                    links.append((at, a, b, older["lift"], newer["lift"],
                                  older["modified"], (b, a) in pairs))
    return links, literal, removed


def stamp(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def build(archive=None, line="Use elevator 853."):
    annual = {}
    data = ca.cohort(2026)
    for year in ca.LOCK:
        period = data if year == 2026 else ca.cohort(year)
        annual[year] = work(period["rows"], *ca.bounds(year))
    rows = {k: v for k, v in data["rows"].items() if v[0][0] >= FIRST}
    raw = SOURCE.read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == DIGEST, "Reduced readings changed")
    source = json.loads(raw)
    require((source["first"], source["stop"], source["archive"]) == (FIRST, STOP, data["archive"]),
            "Wrong snapshot or dates")
    refs = source["refs"]
    result = replay(rows, refs)
    require(result[:2] == interval_check(rows, refs), "Forward decisions disagree with publication intervals")
    if archive:
        original, text = extract(archive, rows)
        require(source == original, "Frozen or literal readings differ")
        require(result == replay(rows, refs, text), "Original and reduced timelines disagree")
    links, literal, removed = result
    directed = {(a, b) for _, a, b, *_ in links}
    require(len(directed) == len(links), "Repeated notice pair")
    first = next(event for event in links if not event[-1])
    at, a, b, old_lift, new_lift, before, _ = first
    require((a, b, old_lift, new_lift) == ("1038229", "1039213", "854", "853"),
            "Recheck the first one-way case against the original wording")
    after = removed[a, b]
    require(before < at < after and rows[a][0][0] == before and rows[a][1][0] > after
            and rows[b][1][:2] == [after, after], "Recheck the withdrawal timeline")
    example = before, at, after
    practice = try_line(rows, refs, example, line)
    if archive:
        require(practice == try_line(rows, refs, example, line, text), "Practice decision differs")
    return dict(annual=annual, recent=work(rows, FIRST, STOP), links=links, practice=practice,
                only_reader=directed - literal, only_literal=literal - directed,
                overlap=len(directed & literal), example=example)


def try_line(rows, refs, example, line, text=None):
    """Show only the two Back Bay sources. Do not retain, print or send the draft."""
    lookup = {(k, t): targets for k, t, targets, _ in refs}
    records = []
    for key in ("1038229", "1039213"):
        for t, closed, start, end, lift, *_ in rows[key]:
            if t > example[-1]:
                continue
            r = dict(id=key, modified=t, closed=closed, start=start, end=end,
                     lift=lift, targets=lookup.get((key, t), []))
            if text is not None and closed is None:
                r.update(text[key, t])
            records.append(r)
    decisions = []
    for at in example:
        result = engine.inspect(records, at, reader=reduced_reader if text is None else None)
        require(not result["conflicts"] and result["status"] == "unknown", "Uncertain time window")
        decision, = engine.annotate(result, "back-bay", [{"id": "test", "text": line}])
        decisions.append((at, len({(e["source"], e["target"]) for e in result["possible"]}),
                          decision["action"], decision["matched"]))
    return decisions


def facts(result):
    links = result["links"]
    require(not result["only_reader"] and not result["only_literal"] and
            result["overlap"] == len(links), "Revisit the literal comparison")
    counts = Counter(r[1] for r in links)
    by_day = Counter(stamp(r[0])[:10] for r in links)
    return dict(pairs=len(links), older=len(counts), newer=len({r[2] for r in links}),
                days=len(by_day), span=(STOP-FIRST)//86400, peak=max(by_day.values()),
                directions=len({r[3:5] for r in links}), most=counts["1038229"],
                reciprocal=sum(r[-1] for r in links), single=sum(not r[-1] for r in links),
                total=dict(sum((Counter(v) for v in result["annual"].values()), Counter())),
                recent=result["recent"])


def table(result):
    def row(period, r):
        columns = ("alerts", "versions", "baseline", "reads", "repeat", "clock")
        return "| " + str(period) + " | " + " | ".join(f"{r[key]:,}" for key in columns) + " |"

    f = facts(result)
    return "\n".join([
        "| Created in | Alerts | Versions | Skip unchanged withdrawals | Read on text change | Difference | Clock checks |",
        "|---|---:|---:|---:|---:|---:|---:|",
        *(row(year, values) for year, values in result["annual"].items()),
        row("All six periods", f["total"]),
        row("Oct 1–Dec 27, 2026 only", f["recent"]),
    ])


def history(result):
    yield "| Publication in UTC | Older ID | New ID | Lifts | Points back? |"
    yield "|---|---:|---:|---|---|"
    for at, a, b, x, y, _, back in result["links"]:
        yield f"| {stamp(at)} | {a} | {b} | {x} → {y} | {'Yes' if back else 'No'} |"


def verify_report(result, report):
    f = facts(result)
    terms = [table(result), "\n".join(history(result)), *(stamp(t) for t in result["example"]),
             f"{f['pairs']} links", f"{f['older']} earlier notices", f"{f['newer']} new notices",
             f"{f['directions']} distinct directions", f"{f['most']} links",
             f"{f['days']} of {f['span']} UTC days", f"peak of {f['peak']} links",
             f"{f['reciprocal']} pointed back", f"{f['single']} went one way",
             f"{f['total']['timing']:,} timing", f"{f['total']['logs']:,} log",
             f"{f['recent']['reads'] + f['pairs']} reading prompts",
             "A lift-number index found exactly the same pairs."]
    for term in terms:
        require(term in report, "Reconcile the Back Bay report with " + term.splitlines()[0])
    return f


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="verify the recent cohort against the pinned LAMP Parquet file")
    parser.add_argument("--list", action="store_true", help="print every linked alert pair")
    parser.add_argument("--try-line", action="store_true", help="test one fictional draft line read from standard input")
    args = parser.parse_args()
    line = input() if args.try_line else "Use elevator 853."
    require(0 < len(line.strip()) and len(line) <= 1600, "Enter one short example line")
    result = build(args.archive, line)
    f = verify_report(result, REPORT.read_text(encoding="utf-8"))
    print(table(result))
    if args.archive:
        print("Original archive | recent cohort, readings, links and practice decision match")
    print(f"Same {f['pairs']} possible links with either method | {f['older']} older notices | "
          f"{f['newer']} new notices | {f['single']} one-way | 0 definite conflicts")
    print(f"Links appeared on {f['days']} of {f['span']} UTC days | peak {f['peak']} | interval check matched")
    print("Back Bay | 1038229 and 1039213 only | historical | no travel advice")
    for at, pairs, action, matches in result["practice"]:
        print(stamp(at), "UTC | possible links", pairs, "| draft", action, "| matching IDs", ", ".join(matches) or "none")
    print("Every step needs verification. An unchanged draft label means no specific match.")
    if args.list:
        print(*history(result), sep="\n")


if __name__ == "__main__":
    main()
