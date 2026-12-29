"""Audit what changes if a reviewer joins plans only by station and lift."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.busan import REPORT, SHA, exact_reference, read, verify

PATH = ROOT / "data/busan-review.json"


def audit(records, report):
    lines = defaultdict(lambda: defaultdict(list))
    by_location = defaultdict(set)
    by_name = defaultdict(set)
    for r in records:
        lines[r.equipment][r.line].append(r.row)
        by_location[r.location, r.failed].add(r.equipment)
        by_name[r.name, r.failed].add(r.equipment)

    def reciprocal(group, units):
        links = set()
        for r in records:
            destination = exact_reference(r.steps)
            if not destination or "99" in (r.failed, destination) or r.failed == destination:
                continue
            for equipment in units[group(r), destination]:
                if equipment != r.equipment:
                    links.add((r.equipment, equipment))
        return {tuple(sorted((a, b))) for a, b in links if (b, a) in links}

    strict = {tuple(p["equipment"]) for p in report["pairs"]}
    station = reciprocal(lambda r: r.location, by_location)
    names = reciprocal(lambda r: r.name, by_name)
    if not strict <= station <= names:
        raise ValueError("Check relaxed joins")
    issues = {k: dict(v) for k, v in lines.items() if len(v) > 1}
    unresolved = []
    for i in report["rejected"]:
        r = records[i-1]
        dest = exact_reference(r.steps)
        candidates = [s for s in records if s.location == r.location and s.failed == dest]
        if any(s.leg == r.leg for s in candidates):
            raise ValueError("Check another exclusion reason")
        unresolved.append(dict(row=i, station=r.station, equipment=r.equipment, unit=dest,
                               reason="journey" if candidates else "location",
                               other_rows=[x.row for x in candidates]))
    return dict(sha256=SHA, line_labels=issues,
                outside_catalogue=[r.row for r in records if r.line not in ("1","2","3","4")],
                review_pairs=sorted(list(p) for p in strict if set(p).intersection(issues)),
                relaxed_station=sorted(list(p) for p in station-strict),
                relaxed_name=sorted(list(p) for p in names-strict),
                unresolved=unresolved)


def check(summary, report):
    verify(report)
    affected = set(summary["line_labels"])
    flagged = sorted(p["equipment"] for p in report["pairs"] if affected.intersection(p["equipment"]))
    if summary["sha256"] != SHA or flagged != summary["review_pairs"]:
        raise ValueError("Incorrect station flags")
    if sorted(x["row"] for x in summary["unresolved"]) != sorted(report["rejected"]):
        raise ValueError("A rejected case was lost")
    if not all(p in summary["relaxed_name"] for p in summary["relaxed_station"]):
        raise ValueError("Inconsistent station check")
    if any(p["equipment"] in summary["relaxed_name"] for p in report["pairs"]):
        raise ValueError("Pair counted twice")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--csv", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    report = json.loads(REPORT.read_bytes())
    if args.record and not args.csv:
        cli.error("--record requires --csv")
    if args.csv:
        result = audit(read(args.csv, True)[0], report)
        check(result, report)
        if args.record:
            with PATH.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(result, out, ensure_ascii=False, indent=2)
                out.write("\n")
        if result != json.loads(PATH.read_bytes()):
            raise ValueError("Integrity report changed")
    result = json.loads(PATH.read_bytes())
    check(result, report)
    print(len(result["review_pairs"]), "pairs with line questions,",
          len(result["unresolved"]), "unresolved rows,",
          len(result["relaxed_name"]), "extra candidates from matching by name")
