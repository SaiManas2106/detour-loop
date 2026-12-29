"""Independent SQL check of the editor's visible revisions and change explanations."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import engine
from revisions import explain

DATA = ROOT / "data"
SOURCE = DATA / "revision-census.json"
REPORT = DATA / "revision-results.json"
FIRST, STOP = 1640995200, 1672531200

# Retain a local integer for each distinct heading and body within an alert.
# Equality is preserved. The text itself is unnecessary for this task.
EXTRACT = """
WITH cohort AS (
 SELECT DISTINCT id FROM read_parquet($file)
 WHERE effect_detail='ELEVATOR_CLOSURE' AND created_timestamp >= $lo
 AND created_timestamp < $hi AND last_modified_timestamp < $hi
), revisions AS (
 SELECT DISTINCT CAST(id AS VARCHAR) id, last_modified_timestamp AS pub,
 closed_timestamp AS withdrawn, "active_period.start_timestamp" AS lo,
 "active_period.end_timestamp" AS hi, CAST("informed_entity.facility_id" AS VARCHAR) AS lift,
 "header_text.translation.text" AS head, "description_text.translation.text" AS body,
 effect_detail AS effect
 FROM read_parquet($file) SEMI JOIN cohort USING(id)
 WHERE last_modified_timestamp < $hi
)
SELECT id, pub, withdrawn, lo, hi, lift,
 dense_rank() OVER (PARTITION BY id ORDER BY head),
 dense_rank() OVER (PARTITION BY id ORDER BY body)
FROM revisions ORDER BY id, pub, lift, lo, hi, withdrawn, 7, 8
"""

# The oracle independently selects and classifies source versions in SQLite.
# Deliberately do not use engine.snapshot, its helpers, or its labels as inputs.
REFERENCE = """
WITH times AS (
 SELECT id, pub AS t FROM src UNION SELECT id, lo FROM src
 UNION SELECT id, hi FROM src UNION SELECT id, withdrawn FROM src
), offsets(d) AS (VALUES(-1),(0),(1)), samples AS (
 SELECT DISTINCT id, t+d AS at FROM times CROSS JOIN offsets
 WHERE t+d >= ? AND t+d < ?
), visible AS (
 SELECT s.id,s.at,r.pub,r.lift,r.head,r.body,r.lo,r.hi,
        CASE WHEN r.withdrawn <= s.at THEN r.withdrawn END AS closed,
        CASE WHEN r.pub IS NULL THEN NULL
             WHEN r.withdrawn <= s.at THEN 'withdrawn'
             WHEN r.lo IS NULL OR r.hi<=r.lo THEN 'unknown'
             WHEN r.lo>s.at THEN 'scheduled'
             WHEN r.hi IS NULL THEN 'open'
             WHEN s.at<r.hi THEN 'active' ELSE 'elapsed' END AS status
 FROM samples s LEFT JOIN src r ON r.id=s.id AND r.pub=(
     SELECT MAX(pub) FROM src x WHERE x.id=s.id AND x.pub<=s.at)
), paired AS (
 SELECT *,lag(pub) OVER w AS prev, lag(status) OVER w AS ps,
        lag(head) OVER w AS ph,lag(body) OVER w AS pb,
        lag(lo) OVER w AS pl,lag(hi) OVER w AS pe,lag(closed) OVER w AS pc
 FROM visible WINDOW w AS (PARTITION BY id ORDER BY at)
)
SELECT *, (prev IS NOT NULL AND (ph IS NOT head OR pb IS NOT body)) AS wording,
          (prev IS NOT NULL AND (pl IS NOT lo OR pe IS NOT hi)) AS window_change,
          (prev IS NOT NULL AND pc IS NOT closed) AS withdrawal,
          (prev IS NOT NULL AND ps IS NOT status) AS state_change
FROM paired ORDER BY id,at
"""


def previous_ids():
    # Conservative exclusion. Also exclude a numeric ID if it occurs as an
    # unrelated stand-alone number in an earlier public data file.
    used = set()
    for path in DATA.glob("*.json"):
        if not path.name.startswith("revision-"):
            used.update(re.findall(r"(?<!\d)\d{6}(?!\d)", path.read_text(encoding="utf-8-sig")))
    return used


def extract(path, first=FIRST, stop=STOP):
    import duckdb
    if not path.is_file() or any(ch in str(path) for ch in "*?[]"):
        raise ValueError("Provide the original local Parquet file.")
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != json.loads((DATA / "incidence.json").read_bytes())["sha256"]:
        raise ValueError("Different source snapshot. Keep comparisons separate.")
    with duckdb.connect(":memory:", config=dict(threads=3, autoload_known_extensions=False,
                                               autoinstall_known_extensions=False)) as db:
        raw = db.execute(EXTRACT, dict(file=str(path.resolve()), lo=first, hi=stop)).fetchall()
    groups = defaultdict(list)
    for key, *row in raw:
        groups[key].append(row)
    data, excluded = {}, {}
    for key, items in groups.items():
        lifts = {r[4] for r in items}
        if len({r[0] for r in items}) != len(items):
            excluded[key] = "multiple versions at one timestamp"
        elif len(lifts) != 1 or not (items[0][4] or "").isdigit():
            excluded[key] = "uncertain identity"
        else:
            data[key] = items
    return dict(archive=digest, total=len(groups), revisions=len(raw), excluded=excluded,
                prior=sorted(previous_ids().intersection(data)), rows=data)


def oracle(rows, first=FIRST, stop=STOP):
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    try:
        db.execute("CREATE TABLE src(id TEXT,pub INTEGER,withdrawn INTEGER,lo INTEGER,hi INTEGER,"
                   "lift TEXT,head INTEGER,body INTEGER,PRIMARY KEY(id,pub))")
        db.executemany("INSERT INTO src VALUES (?,?,?,?,?,?,?,?)",
                       ([k, *r] for k, entries in rows.items() for r in entries))
        yield from db.execute(REFERENCE, (first, stop))
    finally:
        db.close()


def expected_fields(r):
    if r["pub"] is None:
        return []
    if r["prev"] is None:
        return ["appeared"]
    fields = [name for key, name in (("wording", "wording"), ("window_change", "window"),
              ("withdrawal", "withdrawal"), ("state_change", "state")) if r[key]]
    return fields or (["metadata"] if r["prev"] != r["pub"] else [])


def evaluate(data, first=FIRST, stop=STOP):
    all_ids = data["rows"]
    prior = set(data["prior"])
    if (len(all_ids) + len(data["excluded"]) != data["total"] or not prior <= all_ids.keys()
            or data["archive"] != json.loads((DATA / "incidence.json").read_bytes())["sha256"]):
        raise ValueError("Changed cohort")
    totals, fresh = Counter(), Counter()
    failures = []
    last = None
    clock_ids = set()
    for r in oracle(all_ids, first, stop):
        key, at = r["id"], r["at"]
        if key != last:
            last, before = key, []
            rows = [dict(id=key, modified=t, closed=c, start=lo, end=hi, lift=lift, header=h, text=b)
                    for t, c, lo, hi, lift, h, b in all_ids[key]]
        visible = engine.snapshot(rows, at)
        prefix = [dict(n, closed=None if (n["closed"] or 0) > at else n["closed"])
                  for n in rows if n["modified"] <= at]
        strict = engine.snapshot(prefix, at)
        expected = [] if r["pub"] is None else [dict(id=key, modified=r["pub"], closed=r["closed"],
                     start=r["lo"], end=r["hi"], lift=r["lift"], header=r["head"],
                     text=r["body"], state=r["status"])]
        fields = expected_fields(r)
        actual = explain(before, visible)
        target = [dict(id=key, lift=r["lift"], previous=r["ps"], state=r["status"],
                       fields=fields)] if fields else []
        clock = bool(r["state_change"] and r["pub"] == r["prev"])
        if clock:
            clock_ids.add(key)
        checks = dict(snapshot=visible != expected, future=visible != strict, explanation=actual != target)
        for name, bad in checks.items():
            if bad:
                failures.append([key, at, name])
        counts = dict(points=1, changed=int(bool(fields)), quiet=int(not fields),
                      clock=int(clock), expiry=int(clock and r["status"] == "elapsed"),
                      **{k+"_errors":int(v) for k,v in checks.items()})
        totals.update(counts)
        totals.update(fields)
        if key not in prior:
            fresh.update(counts)
            fresh.update(fields)
        before = visible
    return dict(census_sha256=hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest(),
                alerts=len(all_ids), excluded=data["excluded"], new_ids=len(all_ids)-len(prior),
                all=dict(totals), new=dict(fresh), clock_alerts=len(clock_ids), failures=failures)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--capture", action="store_true")
    args = parser.parse_args()
    if args.capture:
        if not args.archive or SOURCE.exists() or REPORT.exists():
            parser.error("Capture only once with the pinned archive before any results exist.")
        data = extract(args.archive)
        # One history per line to keep changes auditable.
        header = {k:v for k,v in data.items() if k != "rows"}
        lines = [json.dumps(k)+": "+json.dumps(v, separators=(",",":")) for k,v in data["rows"].items()]
        SOURCE.write_text(json.dumps(header)[:-1]+', "rows": {\n'+',\n'.join(lines)+'\n}}\n',
                          encoding="utf-8", newline="\n")
        REPORT.write_text(json.dumps(evaluate(data), indent=2)+"\n", encoding="utf-8", newline="\n")
    data = json.loads(SOURCE.read_bytes())
    if args.archive and not args.capture:
        rebuilt = extract(args.archive)
        # Later published studies may reuse an ID. The comparison set is
        # defined at the cutoff commit, not by whatever data is added later.
        if not set(data["prior"]) <= set(rebuilt["prior"]):
            raise ValueError("Original exclusion IDs missing")
        if dict(rebuilt, prior=data["prior"]) != data:
            raise ValueError("Archive input changed")
    result = evaluate(data)
    if result != json.loads(REPORT.read_bytes()):
        raise ValueError("Snapshot study diverged from its first result")
    print("Census",result["alerts"],"alerts.",result["all"]["points"],"instants.",
          result["all"]["clock"],"changes without republication.",len(result["failures"]),"disagreements.")
    if result["failures"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
