"""Review a local MassDOT LAMP archive as of one Unix second. See docs/watch.md."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import engine


# No date floor. Even an old record may be the last publication. Choose the
# revision before looking at its type, active period, withdrawal or station.
LATEST = """
WITH latest AS (
    SELECT id, max(last_modified_timestamp) AS last_modified_timestamp
    FROM read_parquet($file)
    WHERE created_timestamp <= $at AND last_modified_timestamp <= $at
    GROUP BY id
)
SELECT DISTINCT id, last_modified_timestamp, "informed_entity.facility_id",
    "active_period.start_timestamp", "active_period.end_timestamp",
    "header_text.translation.text", "description_text.translation.text",
    duration_certainty
FROM read_parquet($file) JOIN latest USING (id, last_modified_timestamp)
WHERE effect_detail = 'ELEVATOR_CLOSURE' AND created_timestamp <= $at
  AND (closed_timestamp IS NULL OR closed_timestamp > $at)
ORDER BY ALL
"""
OPEN_LIMIT = 86400


def load(path, at):
    """Read only necessary fields. Neither load extensions nor make HTTP calls."""
    import duckdb

    if not path.is_file() or any(ch in str(path) for ch in "*?[]"):
        raise ValueError("Supply a single local Parquet file without glob characters.")
    settings = dict(threads=3, memory_limit="750MB", autoinstall_known_extensions=False,
                    autoload_known_extensions=False)
    try:
        with duckdb.connect(":memory:", config=settings) as db:
            records = db.execute(LATEST, {"file": str(path.resolve()), "at": at}).fetchall()
    except duckdb.Error as exc:
        raise ValueError(f"Could not read the LAMP export: {exc}") from exc
    return [dict(id=str(n), modified=mod, lift=str(lift or ""), start=start,
                 end=end, header=header or "", text=body or "", certainty=certainty)
            for n, mod, lift, start, end, header, body, certainty in records]


def disposition(row, counts, at):
    if counts[row["id"]] != 1:
        return "ambiguous_revision"
    match = engine.SINGLE.search(row["header"])
    if not match or match[1] != row["lift"]:
        return "identity_uncertain"
    if row["state"] == "open" and at - max(row["start"], row["modified"]) >= OPEN_LIMIT:
        return "stale_open"
    return row["state"]


def review(rows, at, scope, *, use_headers=True):
    """Inspect all latest rows before narrowing to an editor's watch."""
    report = engine.inspect(rows, at, use_headers=use_headers)
    notices = report["notices"]
    counts = Counter(n["id"] for n in notices)
    station = re.compile(r"(?<!\w)" + re.escape(scope.get("station", ""))
                         + r"(?:\s+station)?\s+elevators?\b", re.I)
    for n in notices:
        n["disposition"] = disposition(n, counts, at)
    if "lift" in scope:
        matched = [n for n in notices if n["lift"] == scope["lift"]]
    else:
        matched = [n for n in notices if station.search(n["header"])]
    watched = {n["id"] for n in matched}
    usable = {n["id"] for n in notices if n["disposition"] in ("active", "open")}

    # Quarantine expired, ambiguous and stale mentions on either side. An open
    # period can generate a lead but never a bounded finding.
    def relevant(edges):
        return [e for e in edges if e["source"] in usable and e["target"] in usable
                and (e["source"] in watched or e["target"] in watched)]

    conflicts = relevant(report["conflicts"])
    possible = relevant(report["possible"])
    # Keep a separate follow-up when one side is still fresh and the other
    # lacks a recent update. This never contributes to a hold or overlap.
    stale = {n["id"]:n for n in notices if n["disposition"] == "stale_open"}
    covered = {(e["from"],e["to"]) for e in conflicts + possible}
    refresh = []
    for edge in report["possible"]:
        a,b = edge["source"],edge["target"]
        link = edge["from"],edge["to"]
        if link in covered or not watched.intersection((a,b)):
            continue
        older = stale.get(a) if b in usable else stale.get(b) if a in usable else None
        if older:
            refresh.append({**edge, "check_notice":older["id"],
                            "last_modified":older["modified"], "reason":"stale_open"})
            covered.add(link)
    related = watched | {e[k] for e in conflicts + possible for k in ("source", "target")}
    focused = usable & watched
    links = [e for e in report["links"] if e["source"] in focused]
    unverified = sorted({e["to"] for e in links} - {e["to"] for e in conflicts + possible})
    pairs = {(e["from"], e["to"]) for e in conflicts}
    if pairs:
        status = "loop" if engine.has_cycle(pairs) else "conflict"
    elif possible:
        status = "possible"
    elif any(n["disposition"] == "active" and n["text"] for n in matched):
        status = "review"
    else:
        status = "unknown"
    return dict(provider="MassDOT via MBTA LAMP", scope=scope, at=at, status=status,
                advisory="Historical editorial review only. No assurance of access or service.",
                matched_ids=sorted(watched), conflicts=conflicts, possible=possible, needs_refresh=refresh,
                unverified=unverified, notices=[n for n in notices if n["id"] in related])


def track(report, path):
    """Remember digests only. Never compare a past review with a future one."""
    def digest(obj):
        return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()

    schema = "detour-loop-watch-1"
    before = {}
    if path.exists():
        before = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(before, dict) or before.get("schema") != schema:
            raise ValueError("Unrecognized state file. Choose a new path.")
        if not isinstance(before.get("at"), int) or not isinstance(before.get("notices"), dict):
            raise ValueError("Invalid review history. Choose a new path.")
        if before.get("scope") != report["scope"] or before["at"] > report["at"]:
            raise ValueError("Use a new state file for a different watch or earlier instant.")
    old = before.get("notices", {})
    current = {i: digest([n for n in report["notices"] if n["id"] == i])
               for i in {n["id"] for n in report["notices"]}}
    signature = digest({k: v for k, v in report.items() if k != "at"})
    state = dict(schema=schema, at=report["at"], scope=report["scope"],
                 notices=current, signature=signature)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as f:
        json.dump(state, f, sort_keys=True)
    Path(f.name).replace(path)
    return dict(first=not before, changed=before.get("signature") != signature,
                added=sorted(current.keys() - old.keys()),
                revised=sorted(k for k in old.keys() & current.keys() if old[k] != current[k]),
                left_review=sorted(old.keys() - current.keys()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--at", type=int, required=True, help="Unix seconds at review time")
    watch = parser.add_mutually_exclusive_group(required=True)
    watch.add_argument("--lift", type=str.strip, help="Exact facility ID, e.g. 965")
    watch.add_argument("--station", type=str.strip, help="Station name from the English heading")
    parser.add_argument("--state", type=Path, help="Optional private JSON path for tracking changes")
    args = parser.parse_args()
    if not 0 <= args.at <= 253402300799 or not (args.lift or args.station):
        parser.error("Use a nonnegative Unix timestamp and a nonempty watch.")
    if any(p and p.as_posix().startswith("//") for p in (args.archive, args.state)):
        parser.error("Use local files only.")
    scope = {"lift": args.lift} if args.lift else {"station": args.station}
    try:
        if args.state and args.state.resolve() == args.archive.resolve():
            parser.error("State must be separate from the archive.")
        rows = load(args.archive, args.at)
        report = review(rows, args.at, scope)
        if args.state:
            report["delta"] = track(report, args.state)
    except ImportError:
        parser.error("DuckDB is required only for archive work. See docs/watch.md.")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
