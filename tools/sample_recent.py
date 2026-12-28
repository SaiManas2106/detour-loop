"""Verify the frozen December description study, with optional original exports.

No network calls. Data provided by MassDOT through MBTA LAMP and V3.
Run from the root with Python 3.11+. Only --archive requires DuckDB.
"""
import argparse
from collections import Counter
from datetime import datetime
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import re
import unicodedata

DATA = Path(__file__).resolve().parents[1] / "data"
ARCHIVE = "d99cb97f8140e3c29f063da1451f61abe4ddb942192c67ee15c2d88e5318db24"
FEED = "ccc7845ac168903892d8945c7bd109d6350fd0a8210fb3f5192309f06a194231"
FROZEN = "7b2dc4a57dfe9d0cf4f0447d7338400e00420016a6e229f11113f43070a88dc1"
START, STOP = 1796083200, 1798416000
PREVIOUS = ("advisories", "holdout", "new_sample", "confirmation", "south-station", "real-boston")


def normal(text):
    text = re.sub(r"\\[rnt]", " ", text or "")
    text = unicodedata.normalize("NFKC", text).casefold()
    return "".join(c for c in text if c.isalpha())


def prior():
    identifiers, descriptions = set(), set()

    def visit(value):
        if isinstance(value, dict):
            if {"id", "lift", "text"} <= value.keys():
                identifiers.add(str(value["id"]))
                descriptions.add(normal(value["text"]))
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    for name in PREVIOUS:
        obj = json.loads((DATA / (name + ".json")).read_text(encoding="utf-8-sig"))
        visit(obj)
        if name == "south-station":
            identifiers.update(map(str, obj["matched_ids"]))
    incidence = json.loads((DATA / "incidence.json").read_text(encoding="utf-8-sig"))
    for mode in ("explicit_end", "bounded_open_included"):
        for record in incidence[mode]["witnesses"]:
            identifiers.update(map(str, record["alerts"]))
    return identifiers, descriptions - {""}


def close_match(key, previous):
    for other in previous:
        if key in other or other in key:
            return True
        comparison = SequenceMatcher(None, key, other, autojunk=False)
        if comparison.real_quick_ratio() >= .90 and comparison.quick_ratio() >= .90 and comparison.ratio() >= .90:
            return True
    return False


def verify_digest(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError("A different export requires a separate study.")


def extract(path):
    import duckdb

    verify_digest(path, ARCHIVE)
    with duckdb.connect(":memory:") as db:
        db.read_parquet(str(path)).create_view("archive")
        source_ids = {str(r[0]) for r in db.sql("select distinct id from archive").fetchall()}
        past = {}
        for cutoff in ("2024-01-01", "2026-12-01"):
            texts = db.execute("""
                select distinct "description_text.translation.text"
                from archive where effect_detail='ELEVATOR_CLOSURE'
                  and created_timestamp < epoch(cast(? as timestamp))
            """, [cutoff]).fetchall()
            past[cutoff] = {normal(t[0]) for t in texts}
        source = db.execute("""
            select distinct id, last_modified_timestamp, "informed_entity.facility_id",
                "header_text.translation.text", "description_text.translation.text", created_timestamp
            from archive where effect_detail='ELEVATOR_CLOSURE'
                and created_timestamp >= ? and created_timestamp < ? and last_modified_timestamp < ?
            order by 2,1,3,4,5
        """, [START, STOP, STOP]).fetchall()
    duplicates = Counter((r[0], r[1]) for r in source)
    previous_ids, previous_words = prior()
    used_ids, used_words = set(previous_ids), set(previous_words)
    cases = []
    for alert, modified, lift, header, text, created in source:
        key = normal(text)
        if not key or key in used_words or str(alert) in used_ids or duplicates[alert, modified] != 1:
            continue
        if not lift or not lift.isdigit() or not re.search(r"\belevator\s+#?" + lift + r"\b", header or "", re.I):
            continue
        used_ids.add(str(alert))
        used_words.add(key)
        cases.append(dict(id=str(alert), lift=lift, text=text, header=header, created=created,
                          modified=modified, source="lamp"))
    return cases, past, source_ids


def feed_record(path):
    verify_digest(path, FEED)
    messages = json.loads(path.read_bytes())["data"]
    lifts = [r for r in messages if r["attributes"]["effect"] == "ELEVATOR_CLOSURE"]
    chosen, = [r for r in lifts if r["id"] == "1052965"]
    a = chosen["attributes"]
    lift, = {v["facility"] for v in a["informed_entity"]}
    return dict(id=chosen["id"], lift=lift, text=a["description"], header=a["header"],
                created=int(datetime.fromisoformat(a["created_at"]).timestamp()),
                modified=int(datetime.fromisoformat(a["updated_at"]).timestamp()), source="api-v3")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Original MBTA LAMP alerts Parquet")
    parser.add_argument("--v3", type=Path, help="Exact contemporaneous MBTA V3 JSON, if retained")
    args = parser.parse_args()
    raw = (DATA / "real-recent.json").read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != FROZEN:
        raise ValueError("The frozen sample changed.")
    rows = json.loads(raw)
    ids, words = prior()
    seen = set(words)
    for r in rows:
        key = normal(r["text"])
        if not key or key in seen or r["id"] in ids:
            raise ValueError("Overlapping source or normalized description.")
        if r["near_prior"] != close_match(key, words):
            raise ValueError("Near-match indicator changed.")
        seen.add(key)
        ids.add(r["id"])
    live, = [r for r in rows if r["source"] == "api-v3"]
    if args.archive:
        archived, past, known = extract(args.archive)
        if live["id"] in known:
            raise ValueError("The API record was already archived.")
        saved = [r for r in rows if r["source"] == "lamp"]
        for original, row in zip(archived, saved, strict=True):
            if any(row[k] != value for k, value in original.items()):
                raise ValueError("Historical source metadata changed.")
        for row in rows:
            key = normal(row["text"])
            for cutoff, flag in (("2024-01-01", "novel_pre2024"), ("2026-12-01", "novel_predecember")):
                if row[flag] != (key not in past[cutoff]):
                    raise ValueError("Incorrect archive overlap indicator.")
    if args.v3 and any(live[k] != value for k, value in feed_record(args.v3).items()):
        raise ValueError("API projection changed.")
    print("Verified", len(rows), "December descriptions, including one V3 observation.")


if __name__ == "__main__":
    main()
