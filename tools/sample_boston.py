"""Reproduce the Boston descriptions without using the manually assigned labels.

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
PRIOR = ("holdout", "advisories", "new_sample", "confirmation", "south-station")
THRESHOLD = 0.90
SUBSTRING_MIN = 20
QUERY = """
    SELECT DISTINCT id, "informed_entity.facility_id",
           "description_text.translation.text", "header_text.translation.text",
           created_timestamp, last_modified_timestamp, year(created_datetime)
    FROM read_parquet(?)
    WHERE year(created_datetime) BETWEEN 2019 AND 2022
      AND year(last_modified_datetime) BETWEEN 2019 AND 2022
      AND effect_detail = 'ELEVATOR_CLOSURE'
      AND regexp_full_match("informed_entity.facility_id", '[0-9]+')
      AND length(trim("description_text.translation.text")) > 0
    ORDER BY 1, 6 DESC, 2, 3, 4, 5, 7
"""


def key(text):
    """Keep only letters. Ignore punctuation, case, spacing and all numbers."""
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalpha())


def excluded():
    ids, wording = set(), set()
    for name in PRIOR:
        rows = json.loads((DATA / f"{name}.json").read_text(encoding="utf-8-sig"))
        if name == "south-station":
            rows = rows["notices"]
        elif name != "advisories":
            rows = [r for case in rows for r in case["rows"]]
        for row in rows:
            ids.add(str(row["id"]))
            wording.add(key(row["text"] or ""))
    return ids, wording


def similar(candidate, seen):
    for previous in seen:
        previous.set_seq1(candidate)
        if (previous.real_quick_ratio() >= THRESHOLD
                and previous.quick_ratio() >= THRESHOLD
                and previous.ratio() >= THRESHOLD):
            return True
    return False


def sample(archive):
    ids, wording = excluded()
    alerts = defaultdict(list)
    with duckdb.connect() as db:
        for row in db.execute(QUERY, [str(archive)]).fetchall():
            alerts[str(row[0])].append(row)
    counts = Counter(prior_ids=len(ids), prior_wordings=len(wording), eligible=len(alerts))
    seen = [SequenceMatcher(None, "", s, autojunk=False) for s in sorted(wording)]
    unique = set()
    selected = []
    for alert_id, revisions in alerts.items():
        if alert_id in ids or any(key(r[2]) in wording for r in revisions):
            counts["prior"] += 1
            continue
        _, lift, text, header, created, modified, year = revisions[0]
        if len({r[1] for r in revisions}) != 1 or not re.search(
            rf"\belevator\s*#?\s*{lift}\b", header or "", re.I
        ):
            counts["unclear_source"] += 1
            continue
        signature = key(text)
        if signature in unique:
            counts["repeats"] += 1
            continue
        unique.add(signature)
        if similar(signature, seen):
            counts["near"] += 1
            continue
        seen.append(SequenceMatcher(None, "", signature, autojunk=False))
        selected.append(dict(id=alert_id, lift=lift, text=text, header=header,
                             created=created, modified=modified, year=year))
    # A closure preface can make an otherwise identical notice look different.
    # Run this after the full-text comparison so it cannot reintroduce a variant.
    signatures = set(wording)
    final = []
    for row in selected:
        candidate = key(row["text"])
        if any(min(len(candidate), len(other)) >= SUBSTRING_MIN
               and (candidate in other or other in candidate) for other in signatures):
            counts["embedded"] += 1
            continue
        signatures.add(candidate)
        final.append(row)
    counts["selected"] = len(final)
    return final, dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--check", action="store_true", help="compare source fields with the study file")
    args = parser.parse_args()
    rows, counts = sample(args.archive)
    print(json.dumps(counts, sort_keys=True))
    if args.check:
        body = (DATA / "real-boston.json").read_bytes().replace(b"\r\n", b"\n")
        study = json.loads(body)
        raw = [{k: v for k, v in r.items() if k not in ("expected", "reason")} for r in study]
        if raw != rows:
            raise SystemExit("Study records differ from the sampled rows.")
        for row in study:
            ids = row["expected"]
            if not (isinstance(ids, list) and len(ids) == len(set(ids)) and row["reason"].strip()
                    and row["lift"] not in ids and all(isinstance(s, str) and s.isdigit()
                    and s in re.findall(r"\d+", row["text"]) for s in ids)):
                raise SystemExit(f"Invalid annotation on alert {row['id']}.")
        print("Year counts:", dict(Counter(r["year"] for r in study)))
        print("Positive rows:", sum(bool(r["expected"]) for r in study))
        print("ID counts:", dict(Counter(len(r["expected"]) for r in study)))
        print("SHA-256 (LF):", hashlib.sha256(body).hexdigest())


if __name__ == "__main__":
    main()
