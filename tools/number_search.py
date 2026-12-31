"""Compare field-based number rules to locked local predictions, with no hosted calls."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import change_audit as audit

DATA = audit.source.FOLDER / "number-search.json"
REPORT = ROOT / "docs" / "number-search.md"
LOCK = "b2ee35ac01ad049cb2c5b174931c57beaa06ad012666e1a0cecf96a8efd15340"
METHODS = ("Three digits", "Equipment words", "Exclude heading IDs", "Frozen reader")
DIGITS = re.compile(r"\b\d{3}\b")
MARK = r"(?:no\.?\s*)?(?:[:#]\s*)?"
JOIN = r"(?:,\s*(?:(?:and|or)\s+)?|[/&]|\b(?:and|or)\b)"
EQUIPMENT = re.compile(
    rf"\b(?:elevator|lift)s?\b\s*({MARK}\d+\b(?:\s*{JOIN}\s*{MARK}\d+\b)*)", re.I)


def fields(text):
    text = unicodedata.normalize("NFKC", text)
    nearby = {n for match in EQUIPMENT.finditer(text) for n in re.findall(r"\d+", match[1])}
    return sorted(set(DIGITS.findall(text))), sorted(nearby)


def record(rows, sources):
    """Match the original locked sample and export numeric matches only."""
    matches = []
    for (ref, _), (alert, at, heading, body, facility) in zip(rows, sources, strict=True):
        if (alert, at, audit.source.lamp.digest(heading + "\n" + body),
                audit.source.lamp.digest(str(facility))) != (
                ref["id"], ref["modified"], ref["digest"], ref["facility"]):
            raise ValueError("Check original alert, fields and order")
        hd, he = fields(heading)
        bd, be = fields(body)
        matches.append([alert, at, hd, bd, he, be])
    return matches


def archive_rows(path, rows):
    # Reuse the locked IDs. Repeating the original discovery process would
    # incorrectly exclude IDs mentioned in studies published afterwards.
    ids = {ref["id"] for ref, _ in rows}
    return [r for r in audit.source.select(path, set()) if r[0] in ids]


def roles(passenger, affected):
    p, a = set(passenger), set(affected)
    return dict(passenger=p, affected=a, overlap=p & a)


def comparisons(rows, records):
    decisions = []
    for (ref, result), (alert, at, hd, bd, he, be) in zip(rows, records, strict=True):
        if (alert, at) != (ref["id"], ref["modified"]):
            raise ValueError("Number search order changed")
        for i, ids in enumerate((hd, bd, he, be)):
            if (not isinstance(ids, list) or ids != sorted(set(ids)) or
                    not all(isinstance(n, str) and n.isdecimal() and (i >= 2 or len(n) == 3)
                            for n in ids)):
                raise ValueError("Only sorted numeric IDs are expected")
        local = result["current"]
        output = [roles(bd, hd), roles(be, he), roles(set(bd)-set(hd), hd),
                  roles(local["passenger"], local["affected"])]
        decisions.append(dict(alert=alert, at=at, pattern=ref["pattern"],
                              truth=roles(ref["expected"], ref["affected"]),
                              methods=dict(zip(METHODS, output, strict=True))))
    return decisions


def tally(cases):
    results = {}
    for method in METHODS:
        counts = Counter()
        for row in cases:
            truth, trial = row["truth"], row["methods"][method]
            exact = trial == truth
            other = row["methods"]["Frozen reader"] == truth
            counts["exact"] += exact
            counts["reader_only"] += other and not exact
            counts["rule_only"] += exact and not other
            counts["both"] += exact and other
            counts["neither"] += not exact and not other
            for role, ids in truth.items():
                counts[role+"_correct"] += len(trial[role] & ids)
                counts[role+"_extra"] += len(trial[role] - ids)
                counts[role+"_missed"] += len(ids - trial[role])
        results[method] = dict(counts)
    return results


def groups(cases):
    first = {}
    for row in cases:
        first.setdefault(row["pattern"], row)
    return [(cases, tally(cases)), (list(first.values()), tally(first.values()))]


def load():
    if audit.nv.reader_digest() != audit.nv.READER:
        raise ValueError("Check frozen reader")
    return comparisons(audit.saved(), audit.update.checked(DATA, LOCK))


def table(cases, stats):
    lines = ["| Method | Passenger | Affected | Both roles for same ID | Exact versions |",
             "|---|---:|---:|---:|---:|"]
    for method, row in stats.items():
        def score(role):
            return " / ".join(str(row[role+"_"+k]) for k in ("correct", "extra", "missed"))
        lines.append(f"| {method} | {score('passenger')} | {score('affected')} | {score('overlap')} "
                     f"| {row['exact']} of {len(cases)} |")
    lines += ["", "| Compare with reader | Both exact | Reader alone exact | Rule alone exact | Neither exact |",
              "|---|---:|---:|---:|---:|"]
    for method in METHODS[:-1]:
        row = stats[method]
        lines.append(f"| {method} | {row['both']} | {row['reader_only']} | {row['rule_only']} | {row['neither']} |")
    return "\n".join(lines)


def complete_alerts(cases, method):
    """Count alert histories for which every retained version agrees in both roles."""
    ids = {r["alert"] for r in cases}
    missed = {r["alert"] for r in cases if r["methods"][method] != r["truth"]}
    return len(ids - missed)


def facts(cases):
    rule, reader = "Equipment words", "Frozen reader"
    totals = tally(cases)
    diff = Counter(r["alert"] for r in cases if r["methods"][reader] != r["methods"][rule])
    return dict(versions=len(cases), alerts=len({r["alert"] for r in cases}),
                reader=totals[reader]["exact"], rule=totals[rule]["exact"],
                reader_all=complete_alerts(cases, reader), rule_all=complete_alerts(cases, rule),
                swings=len(diff), disagreement=sum(diff.values()),
                reader_only=totals[rule]["reader_only"], rule_only=totals[rule]["rule_only"])


def check_report(cases, report):
    f = facts(cases)
    for subset in groups(cases):
        if report.count(table(*subset)) != 1:
            raise ValueError("Check both number search tables and the paired outcomes")
    for fragment in (f"{f['reader']} vs {f['rule']} of {f['versions']} versions",
                     f"{f['reader_all']} vs {f['rule_all']} of {f['alerts']} alerts",
                     f"{f['disagreement']} revisions of {f['swings']} alerts", "AI-assisted",
                     "exploratory", "522207", "551762", "635394"):
        if fragment not in report:
            raise ValueError("Check number search narrative")
    return f


def verified():
    return check_report(load(), REPORT.read_text(encoding="utf-8"))


def inspect(cases, alert):
    selected = [r for r in cases if r["alert"] == alert]
    if not selected:
        raise ValueError("No matching alert in this cohort")
    for row in selected:
        print("Alert", alert, "revision", row["at"], "(UTC epoch seconds)")
        for name, result in {"Reference": row["truth"], **row["methods"]}.items():
            print(name, *(k+"="+(",".join(sorted(v)) or "-") for k, v in result.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="verify original pinned LAMP Parquet with DuckDB")
    parser.add_argument("--alert", type=int, help="inspect numeric decisions at every revision")
    args = parser.parse_args()
    cases = load()
    print(check_report(cases, REPORT.read_text(encoding="utf-8")))
    if args.archive:
        rows = audit.saved()
        if record(rows, archive_rows(args.archive, rows)) != audit.update.checked(DATA, LOCK):
            raise ValueError("Numbers differ from the original capture")
        print("Source fields reproduce every number match")
    if args.alert is not None:
        inspect(cases, args.alert)
    else:
        for section in groups(cases):
            print(table(*section), "\n")
        print("Boston only. Historical revisions with AI-assisted labels.")


if __name__ == "__main__":
    main()
