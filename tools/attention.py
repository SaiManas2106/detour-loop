"""Reproduce the two-year comparison of prompts, including non-publication events."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import engine
import revisions
from tools import revision_audit as audit

YEARS = {2021: ("attention-2021.json", 1609459200, audit.FIRST),
         2022: ("revision-census.json", audit.FIRST, audit.STOP)}
DEST = audit.DATA / "attention-results.json"


def evaluate(rows, first, stop):
    """Compare every event, including its reasons, with the independent SQLite view."""
    counts = Counter()
    failures, examples = [], {}
    prior_id = None
    for r in audit.oracle(rows, first, stop):
        key, at = r["id"], r["at"]
        if prior_id != key:
            prior_id, before, previous_prefix = key, [], []
            series = [dict(id=key, modified=t, closed=c, start=lo, end=hi, lift=lift, header=h, text=b)
                      for t,c,lo,hi,lift,h,b in rows[key]]
        now = engine.snapshot(series, at)
        limited = engine.snapshot([dict(n, closed=None if (n["closed"] or 0)>at else n["closed"])
                                   for n in series if n["modified"]<=at], at)
        actual = revisions.queue(before, now)
        strict = revisions.queue(previous_prefix, limited)
        before, previous_prefix = now, limited
        counts["points"] += 1
        fields = audit.expected_fields(r)
        # Decide expected work from raw field comparisons, without calling revisions.task.
        published = r["pub"] != r["prev"]
        if r["pub"] is None:
            action = None
        elif r["prev"] is None or r["wording"]:
            action = "read"
        elif r["window_change"] or r["withdrawal"] or r["state_change"]:
            action = "timing"
        else:
            action = "log" if published else None
        expected = [dict(id=key, lift=r["lift"], previous=r["ps"], state=r["status"],
                         fields=fields, task=action)] if action else []
        if actual != expected or actual != strict or now != limited:
            failures.append(dict(id=key, at=at, expected=expected, actual=actual, prefix=strict))
        if not action:
            continue
        counts[action] += 1
        counts["events"] += 1
        counts["published"] += int(published)
        counts["first"] += int(r["prev"] is None)
        counts["updated_text"] += int(bool(r["wording"]))
        counts["unchanged_at_publication"] += int(published and action!="read")
        counts["unchanged_nonwithdrawn"] += int(published and action!="read" and r["status"]!="withdrawn")
        counts["clock"] += int(not published and r["state_change"])
        counts["expiry"] += int(not published and r["status"]=="elapsed")
        counts["both"] += int(action=="read" and any(r[x] for x in ("window_change","state_change","withdrawal")))
        if r["prev"] is not None:
            label = action if published else "clock"
            if label not in examples or at < examples[label]["at"]:
                examples[label] = dict(id=key, at=at, lift=r["lift"], published=published,
                                       previous=r["ps"], state=r["status"], fields=fields)
    return dict(counts=dict(counts), first_examples=examples, failures=failures)


def reproduce(year, archive=None):
    filename, first, stop = YEARS[year]
    data = json.loads((audit.DATA/filename).read_bytes())
    if archive:
        rebuilt = audit.extract(archive, first, stop)
        # Prior-ID novelty isn't a metric for this study.
        if dict(rebuilt,prior=data["prior"]) != data:
            raise ValueError(f"{year} archive or selection changed")
    if len(data["rows"])+len(data["excluded"]) != data["total"]:
        raise ValueError("Invalid cohort")
    if data["archive"] != json.loads((audit.DATA/"incidence.json").read_bytes())["sha256"]:
        raise ValueError("Unrecognized input")
    return dict(alerts=len(data["rows"]), excluded=len(data["excluded"]),
                **evaluate(data["rows"],first,stop))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path)
    parser.add_argument("--record",action="store_true")
    args = parser.parse_args()
    result = {str(year):reproduce(year,args.archive) for year in YEARS}
    if args.record:
        with DEST.open("x",encoding="utf-8",newline="\n") as out:
            json.dump(result,out,indent=2)
            out.write("\n")
    if json.loads(DEST.read_bytes()) != result:
        raise ValueError("Saved comparison changed")
    for year,res in result.items():
        print(year,res["counts"],len(res["failures"]),"disagreements")
        if res["failures"]:
            raise ValueError("Check differences against SQL and prefix-only results")


if __name__=="__main__":
    main()
