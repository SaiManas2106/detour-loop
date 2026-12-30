"""Select changed MBTA records without scoring. The archive and raw wording stay local."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import lamp_wording as lamp

FOLDER = lamp.g.DATA / "relations"
LABELS = FOLDER / "change-labels.json"
RESULTS = FOLDER / "change-readings.json"
FILE = "changes-raw57.json"

SQL = """
select id, last_modified_timestamp, "header_text.translation.text", coalesce("description_text.translation.text",''),
list(distinct "informed_entity.facility_id" order by "informed_entity.facility_id")
from a where effect_detail='ELEVATOR_CLOSURE' and created_timestamp>=$start and last_modified_timestamp<$end
group by all order by 1,2,3,4
"""


def select(archive, known):
    import duckdb
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != json.loads((lamp.g.DATA / "incidence.json").read_bytes())["sha256"]:
            raise ValueError("Check pinned MBTA snapshot")
    alerts = defaultdict(list)
    with duckdb.connect(config={"threads": 3, "memory_limit": "1GB",
                                "autoload_known_extensions": False, "autoinstall_known_extensions": False}) as con:
        con.read_parquet(str(archive)).create_view("a")
        for key, ts, h, b, f in con.execute(SQL, {"start": lamp.epoch(2019), "end": lamp.epoch(2026, 12, 28)}).fetchall():
            alerts[key].append((ts, h, b, f))
    screened = []
    for key, copies in sorted(alerts.items()):
        if key in known or len({row[1:3] for row in copies}) < 2:
            continue
        last = None
        if len(set(r[0] for r in copies)) != len(copies):
            raise ValueError("Ambiguous clock")
        for ts, h, b, f in copies:
            if last == (h, b, f):
                continue
            if len(f) != 1:
                raise ValueError("Ambiguous facility")
            last = h, b, f
            screened.append([key, ts, h, b, f[0]])
    return screened


def known_ids():
    # The eligible alert IDs themselves are pinned by the label lock.
    # This original screen can be repeated against the data tree at 68e84b9.
    known = set()
    for path in list(lamp.g.DATA.glob("*.json")) + list(FOLDER.glob("*.json")):
        if path not in (LABELS, RESULTS):
            known.update(map(int, re.findall(r"(?<!\d)\d{6,7}(?!\d)", path.read_text(encoding="utf-8-sig"))))
    return known


def normalized(text):
    return unicodedata.normalize("NFKC", text).casefold()


def pattern(text):
    return lamp.digest(re.sub(r"[\W_]+", "", re.sub(r"\d+", "0", normalized(text))))


def earlier(folder):
    from tools import relation_study
    prior = set(relation_study.archive(folder).values())
    for name in ("relations-field-20261230.json", "frozen-sources-20261230.json", "lamp-wording.json",
                 "cabins-20261230.json", "street-20261230.json", "scope-20261230.json", "valencia-20261230.json"):
        prior.update(r["text"] for r in json.loads((folder / name).read_bytes()))
    prior.add((folder / "genoawhole-20261230.txt").read_text(encoding="utf-8"))
    prior.update(h + "\n" + b for _, _, _, h, b in json.loads((folder / "updated-wording-review.json").read_bytes()))
    if len(prior) != 1719:
        raise ValueError("Check prior archive")
    for path in lamp.g.DATA.glob("*.json"):
        for record in lamp.g.records(json.loads(path.read_bytes())):
            prior.update(record[k] for k in lamp.FIELDS if isinstance(record.get(k), str) and record[k].strip())
    return prior


def flags(rows, prior):
    masked = {pattern(t) for t in prior}
    plain = {re.sub(r"\W+", "", normalized(t)) for t in prior}
    for _, _, h, b, _ in rows:
        t = h + "\n" + b
        why = []
        if pattern(t) in masked:
            why.append("pattern")
        if re.sub(r"\W+", "", normalized(t)) in plain:
            why.append("text")
        body = re.sub(r"\W+", "", normalized(b))
        if body and any(body in old for old in plain):
            why.append("body")
        yield why


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    rows = select(cli.parse_args().archive, known_ids())
    if LABELS.exists():
        target = [(x["id"], x["modified"], x["digest"]) for x in json.loads(LABELS.read_bytes())]
        if target != [(k, ts, lamp.digest(h + "\n" + b)) for k, ts, h, b, _ in rows]:
            raise ValueError("Check source screen at 68e84b9")
    dest = ROOT / "artifacts" / FILE
    dest.parent.mkdir(exist_ok=True)
    if dest.exists():
        if rows != json.loads(dest.read_bytes()):
            raise ValueError("Source revisions differ from existing local capture")
    else:
        with dest.open("x", encoding="utf-8") as out:
            json.dump(rows, out, ensure_ascii=False)
    print("Selected", len(rows), "versions of", len({r[0] for r in rows}), "alerts")
