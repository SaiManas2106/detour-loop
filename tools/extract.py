"""Reproduce the two curated JSON extracts from a local MassDOT LAMP Parquet export.

The runtime and evaluation never need DuckDB. See docs/sources.md for provenance.
"""

import argparse
import hashlib
import json
from pathlib import Path

import duckdb


SOURCE_SHA256 = "d99cb97f8140e3c29f063da1451f61abe4ddb942192c67ee15c2d88e5318db24"
CHECKED_IN = Path(__file__).resolve().parents[1] / "data"

# Scenario keys group cooperating records, including cross-station references.
EXAMPLES = {
    "chinatown": (665121, 672214),
    "wonderland": (690861, 690862),
    "maverick": (695483, 695484),
    "assembly": (700846, 700847),
    "quincy-adams": (702889, 702890),
}

# Fixed, separately reviewed labels from the English instructions, not calculated
# from the agent's output. Each edge means "this alternative merits review".
# Station, UTC evaluation epoch, source IDs, directed references in the pair.
SAMPLE = (
    ("haymarket", 1705007716, (547469, 547520), (("907", "906"),)),
    ("state", 1705486275, (548250, 548532), (("803", "892"),)),
    ("beachmont", 1705623088, (540318, 549029), ()),
    ("wonderland", 1705660395, (549060, 549061), (("708", "703"),)),
    ("south-station", 1705870276, (549452, 549477), ()),
    ("sullivan-square", 1706882236, (551652, 551660), (("840", "881"), ("881", "840"))),
    ("downtown-crossing", 1709262676, (556439, 556440), (("998", "999"), ("999", "998"))),
    ("davis", 1709837148, (557608, 557609), ()),
    ("savin-hill", 1710672795, (559432, 559433), ()),
    ("wonderland", 1712239395, (563038, 563039), (("711", "710"),)),
    ("south-station", 1712429359, (563498, 563517), (("949", "926"), ("926", "949"))),
    ("courthouse", 1713692717, (565957, 565958), (("937", "938"), ("938", "937"))),
    ("north-station", 1716480076, (572771, 572776), (("909", "731"),)),
    ("oak-grove", 1716758333, (573383, 573384), ()),
    ("alewife", 1717273395, (574674, 574675), (("815", "814"), ("814", "815"))),
    ("fields-corner", 1717709541, (575798, 575821), ()),
    ("downtown-crossing", 1720198875, (581550, 581562), ()),
    ("shawmut", 1721498003, (584356, 584363), ()),
    ("south-station", 1723800136, (589423, 589429), (("918", "919"),)),
    ("kenmore", 1725398296, (592570, 592616), (("948", "972"),)),
    ("wood-island", 1725632597, (593284, 593285), ()),
    ("north-station", 1728402675, (600790, 600805), ()),
    ("revere-beach", 1732033422, (609656, 612236), ()),
    ("medford-tufts", 1734769276, (618894, 618895), (("770", "772"), ("772", "770"))),
)

QUERY = """
SELECT DISTINCT id, "informed_entity.facility_id" AS lift,
    last_modified_timestamp AS modified, "active_period.start_timestamp" AS starts,
    "active_period.end_timestamp" AS ends, closed_timestamp AS closed,
    "header_text.translation.text" AS header, "description_text.translation.text" AS body,
    duration_certainty AS certainty
FROM read_parquet(?)
WHERE effect_detail = 'ELEVATOR_CLOSURE' AND id IN (SELECT unnest(?))
ORDER BY id, modified, starts, ends, lift, closed, header, body, certainty
"""


def load_records(archive):
    groups = list(EXAMPLES.items()) + [(name, ids) for name, _, ids, _ in SAMPLE]
    scope = {n: key for key, ids in groups for n in ids}
    if len(scope) != 2 * len(groups):
        raise ValueError("An alert ID occurs in more than one example or evaluation pair.")
    with duckdb.connect(config={"threads": 2, "memory_limit": "650MB"}) as conn:
        records = conn.sql(QUERY, params=[str(archive), sorted(scope)]).fetchall()
    by_id = {n: [] for n in scope}
    for n, lift, mod, start, end, closed, header, body, certainty in records:
        if not (lift and mod and header and body and (start or closed)):
            raise ValueError(f"Incomplete source record {n} @ {mod}")
        by_id[n].append({
            "id": str(n), "station": scope[n], "lift": str(lift), "modified": mod,
            "start": start, "end": end, "closed": closed,
            "header": header, "text": body, "certainty": certainty,
        })
    for n, rows in by_id.items():
        if not rows or rows[-1]["closed"] is None:
            raise ValueError(f"Missing history or closing revision for {n}")
    return by_id


def extract(archive):
    by_id = load_records(archive)
    examples = [row for ids in EXAMPLES.values() for n in ids for row in by_id[n]]
    sample = []
    for i, (name, at, ids, expected) in enumerate(SAMPLE, 1):
        # Exclude every revision later than the review time from the actual fixture.
        rows = [r for n in ids for r in by_id[n] if r["modified"] <= at]
        if {int(r["id"]) for r in rows} != set(ids):
            raise ValueError(f"Missing as-of records for {ids}")
        lifts = {r["lift"] for r in rows}
        if any(set(edge) != lifts for edge in expected):
            raise ValueError(f"Label and facility mismatch for {ids}")
        sample.append({"name": f"{i:02} {name}", "at": at, "expected": expected, "rows": rows})
    return {"advisories.json": examples, "holdout.json": sample}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Local LAMP_RT_ALERTS.parquet file")
    parser.add_argument("--out", type=Path, help="Write to a new directory instead of checking tracked data")
    parser.add_argument("--allow-updated", action="store_true", help="Compare against a newer archive")
    args = parser.parse_args()
    with args.archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    print(f"Source SHA-256 {digest}")
    if digest != SOURCE_SHA256 and not args.allow_updated:
        parser.error("Archive changed. To inspect differences supply --allow-updated.")
    outputs = extract(args.archive)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    changed = []
    for name, payload in outputs.items():
        encoded = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode()
        print(f"{name}  {len(payload)} entries  {len(encoded)} bytes  {hashlib.sha256(encoded).hexdigest()}")
        if args.out:
            (args.out / name).write_bytes(encoded)
        elif encoded != (CHECKED_IN / name).read_bytes().replace(b"\r\n", b"\n"):
            changed.append(name)
    if changed:
        raise SystemExit(f"Extract differs from bundled files: {', '.join(changed)}")
    if not args.out:
        print("Both extracts match.")


if __name__ == "__main__":
    main()

