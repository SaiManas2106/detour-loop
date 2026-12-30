"""Select unscored wording from a local MBTA LAMP archive. No model import or network access."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import operator_gate as g

SQL = """
with notices as (
 select distinct id, last_modified_timestamp as modified, "informed_entity.facility_id" as facility,
        "header_text.translation.text" as heading, "description_text.translation.text" as body
 from a where effect_detail='ELEVATOR_CLOSURE' and created_timestamp>=$start and created_timestamp<$end
 and last_modified_timestamp<$end
 and len(trim("description_text.translation.text"))>0
), first_copy as (
 select * from notices qualify row_number() over(partition by id order by modified, heading, body, facility)=1
)
select * from first_copy qualify row_number() over(partition by body order by modified desc,id)=1 order by id
"""
FIELDS = ("description", "text", "body", "description_text", "message", "passage", "detail",
          "notice", "description_en", "directions")


def norm(t):
    return " ".join(unicodedata.normalize("NFKC", t).split()).lower()


def digest(t):
    return hashlib.sha256(t.encode()).hexdigest()


def epoch(year, month=1, day=1):
    return int(datetime(year, month, day, tzinfo=timezone.utc).timestamp())


def select(source):
    import duckdb
    with duckdb.connect(config={"threads": 3, "memory_limit": "1GB"}) as con:
        con.read_parquet(str(source)).create_view("a")
        rows = con.execute(SQL, {"start": epoch(2019), "end": epoch(2026, 12, 28)}).fetchall()
    raw = set()
    for path in g.DATA.glob("*.json"):
        for r in g.records(json.loads(path.read_bytes())):
            raw.update(norm(r[k]) for k in FIELDS if isinstance(r.get(k), str))
    prior = set(json.loads((g.DATA / "relations" / "replay.json").read_bytes()))
    result = []
    for alert, modified, facility, heading, body in rows:
        text = heading+"\n"+body
        if norm(body) in raw or digest(body) in prior or digest(text) in prior:
            continue
        result.append(dict(id=alert, modified=modified, digest=digest(text), text=text))
    print("Distinct bodies", len(rows), "after prior wording screen", len(result))
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    args = cli.parse_args()
    target = ROOT / "artifacts" / "lamp-wording.json"
    target.parent.mkdir(exist_ok=True)
    records = select(args.archive)
    with target.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(records, out, ensure_ascii=False, indent=2)
        out.write("\n")
