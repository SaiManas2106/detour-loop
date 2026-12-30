"""Select later revisions without looking at reader decisions. Raw notices stay local."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import lamp_wording as lamp

SQL = """
with notices as (
 select distinct id, last_modified_timestamp as modified, "informed_entity.facility_id" as facility,
        "header_text.translation.text" as heading, "description_text.translation.text" as body
 from a where effect_detail='ELEVATOR_CLOSURE' and created_timestamp>=$start and created_timestamp<$end
 and last_modified_timestamp<$end
 and len(trim("description_text.translation.text"))>0
), first_copy as (
 select * from notices qualify row_number() over(partition by id order by modified, heading, body, facility)=1
), late as (
 select n.* from notices n join first_copy f using (id) where n.modified>f.modified
 and n.body not in (select body from first_copy)
)
select * from late qualify row_number() over(partition by body order by modified,id,heading,facility)=1 order by id,modified,body
"""
FILE = "updated-wording-review.json"


def select(source):
    import duckdb
    dates = {"start": lamp.epoch(2019), "end": lamp.epoch(2026, 12, 28)}
    with duckdb.connect(config={"threads": 3, "memory_limit": "1GB"}) as con:
        con.read_parquet(str(source)).create_view("a")
        first = con.execute(lamp.SQL, dates).fetchall()
        candidates = con.execute(SQL, dates).fetchall()

    seen = {lamp.norm(row[4]) for row in first}
    for path in lamp.g.DATA.glob("*.json"):
        for record in lamp.g.records(json.loads(path.read_bytes())):
            seen.update(lamp.norm(record[k]) for k in lamp.FIELDS if isinstance(record.get(k), str))
    prior = set(json.loads((lamp.g.DATA / "relations" / "replay.json").read_bytes()))
    result = []
    for alert, modified, facility, heading, body in candidates:
        key = lamp.norm(body)
        if key in seen or lamp.digest(body) in prior or lamp.digest(heading + "\n" + body) in prior:
            continue
        seen.add(key)
        result.append([alert, modified, facility, heading, body])
    print("Distinct first bodies", len(first), "later only", len(candidates), "screened in", len(result))
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    args = cli.parse_args()
    rows = select(args.archive)
    dest = ROOT / "artifacts" / FILE
    dest.parent.mkdir(exist_ok=True)
    if dest.exists():
        if rows != json.loads(dest.read_bytes()):
            raise ValueError("Source revisions differ from existing local capture")
        print("Matched existing capture")
    else:
        with dest.open("x", encoding="utf-8") as out:
            json.dump(rows, out, ensure_ascii=False)
