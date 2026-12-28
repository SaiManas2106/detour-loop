"""Reproduce the supplemental network notices using the MBTA LAMP archive.

Data provided by the Massachusetts Department of Transportation (MassDOT).
Source: https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet
"""

import argparse
from collections import Counter, defaultdict
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import re
import unicodedata

import duckdb


DATA = Path(__file__).resolve().parents[1] / "data"
PRIOR = ("holdout", "advisories", "new_sample", "confirmation", "south-station",
         "real-boston", "real-recent")
MENTION = r"\b(?:elev(?:ator)?s?|lifts?)[^a-z0-9]{0,20}(?:no\.?\s*|number\s*)?[0-9]{1,5}\b"
QUERY = """
    SELECT id, effect_detail, "header_text.translation.text" AS header,
           "description_text.translation.text" AS body, created_timestamp,
           last_modified_timestamp,
           list(DISTINCT "informed_entity.facility_id" ORDER BY "informed_entity.facility_id")
               FILTER ("informed_entity.facility_id" IS NOT NULL) AS facilities
    FROM read_parquet(?)
    WHERE id NOT IN (
        SELECT id FROM read_parquet(?) WHERE effect_detail = 'ELEVATOR_CLOSURE' AND id IS NOT NULL
    )
      AND (regexp_matches("header_text.translation.text", ?, 'i')
           OR regexp_matches("description_text.translation.text", ?, 'i'))
    GROUP BY ALL
    ORDER BY id, last_modified_timestamp DESC, header, body, effect_detail, created_timestamp
"""
# Manual exclusion after reading the notice. The blanket outage contradicts
# the specific directions, and there is no reliable way to resolve it here.
CONFLICT = {"1035094"}


def key(text):
    letters = unicodedata.normalize("NFKC", text or "").casefold()
    return "".join(c for c in letters if c.isalpha())


def join(header, body):
    return "\n\n".join(s for s in (header, body) if s)


def exclusions():
    ids, phrases = set(), set()
    for name in PRIOR:
        rows = json.loads((DATA / f"{name}.json").read_text(encoding="utf-8-sig"))
        if name == "south-station":
            rows = rows["notices"]
        elif name not in ("advisories", "real-boston", "real-recent"):
            rows = [r for case in rows for r in case["rows"]]
        for r in rows:
            ids.add(str(r["id"]))
            phrases.add(key(join(r.get("header"), r["text"])))
            phrases.add(key(r["text"]))
            phrases.add(key(r.get("header")))
    return ids, phrases - {""}


def repeats(candidate, signatures):
    if not candidate:
        return False
    for other in signatures:
        if candidate == other:
            return True
        match = SequenceMatcher(None, candidate, other, autojunk=False)
        if match.real_quick_ratio() >= .90 and match.quick_ratio() >= .90 and match.ratio() >= .90:
            return True
    return False


def sample(archive):
    ids, prior = exclusions()
    revisions = defaultdict(list)
    with duckdb.connect() as db:
        for row in db.execute(QUERY, [str(archive), str(archive), MENTION, MENTION]).fetchall():
            revisions[str(row[0])].append(row)
    counts = Counter(candidates=len(revisions))
    selected, seen = [], set()
    for alert_id, versions in revisions.items():
        _, effect, header, body, created, modified, facilities = versions[0]
        text = join(header, body)
        facilities = facilities or []
        if alert_id in ids or repeats(key(text), prior) or repeats(key(body), prior):
            counts["prior"] += 1
            continue
        if len(facilities) == 1 and re.search(
            rf"\belevator\s*#?\s*{re.escape(facilities[0])}\b", header or "", re.I
        ):
            counts["single_lift"] += 1
            continue
        if alert_id in CONFLICT:
            counts["conflict"] += 1
            continue
        if repeats(key(text), seen):
            counts["repeats"] += 1
            continue
        seen.add(key(text))
        selected.append(dict(id=alert_id, lift=None, text=text, header=header, description=body,
                             effect_detail=effect, facility_ids=facilities,
                             created=created, modified=modified))
    counts["selected"] = len(selected)
    return selected, dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--check", action="store_true", help="compare source fields with the study")
    args = parser.parse_args()
    rows, counts = sample(args.archive)
    print(json.dumps(counts, sort_keys=True))
    if args.check:
        body = (DATA / "real-network.json").read_bytes().replace(b"\r\n", b"\n")
        study = json.loads(body)
        raw = [{k: v for k, v in r.items() if k not in ("expected", "reason")} for r in study]
        if raw != rows:
            raise SystemExit("Study records differ from the sampled notices.")
        for row in study:
            ids = row["expected"]
            if not (isinstance(ids, list) and len(ids) == len(set(ids)) and row["reason"].strip()
                    and all(isinstance(s, str) and s.isdigit()
                            and s in re.findall(r"\d+", row["text"]) for s in ids)):
                raise SystemExit(f"Invalid annotation on alert {row['id']}.")
        print("Effects:", dict(Counter(r["effect_detail"] for r in study)))
        print("ID counts:", dict(Counter(len(r["expected"]) for r in study)))
        print("SHA-256 (LF):", hashlib.sha256(body).hexdigest())


if __name__ == "__main__":
    main()
