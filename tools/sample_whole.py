"""Reproduce the 2023–2025 whole-notice study without reading any annotations.

Data provided by the Massachusetts Department of Transportation (MassDOT).
Source: https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet
"""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

import duckdb

if __package__:
    from .sample_network import DATA, MENTION, PRIOR, join, key, repeats
else:
    from sample_network import DATA, MENTION, PRIOR, join, key, repeats


QUERY = """
    SELECT id, effect_detail, "header_text.translation.text" AS header,
           "description_text.translation.text" AS body, created_timestamp,
           last_modified_timestamp,
           list(DISTINCT "informed_entity.facility_id" ORDER BY "informed_entity.facility_id")
               FILTER ("informed_entity.facility_id" IS NOT NULL) AS facilities
    FROM read_parquet(?)
    WHERE year(created_datetime) BETWEEN 2023 AND 2025
      AND year(last_modified_datetime) BETWEEN 2023 AND 2025
      AND effect_detail = 'ELEVATOR_CLOSURE'
      AND regexp_matches("header_text.translation.text", ?, 'i')
    GROUP BY ALL
    ORDER BY id, last_modified_timestamp DESC, header, body, created_timestamp
"""


def sentence_key(text):
    """Compare descriptions even if the exit and boarding instructions trade places."""
    return "".join(sorted(key(s) for s in re.split(r"[.!?\n]+", text or "")))


def exclusions():
    ids, announcements, bodies, sentences = set(), set(), set(), set()
    for name in (*PRIOR, "real-network"):
        rows = json.loads((DATA / f"{name}.json").read_text(encoding="utf-8-sig"))
        if name == "south-station":
            rows = rows["notices"]
        elif name in ("holdout", "new_sample", "confirmation"):
            rows = [r for case in rows for r in case["rows"]]
        for r in rows:
            ids.add(str(r["id"]))
            body = r["description"] if name == "real-network" else r["text"]
            announcements.add(key(join(r.get("header"), body)))
            if body:
                bodies.add(key(body))
                sentences.add(sentence_key(body))
    return ids, announcements | bodies, bodies, sentences


def sample(archive):
    ids, prior, bodies, sentences = exclusions()
    latest = {}
    with duckdb.connect() as db:
        for row in db.execute(QUERY, [str(archive), MENTION]).fetchall():
            latest.setdefault(str(row[0]), row)

    counts = Counter(candidates=len(latest))
    unique = {}
    for alert_id, row in latest.items():
        if alert_id in ids:
            counts["prior_id"] += 1
            continue
        signature = key(join(row[2], row[3]))
        if signature in prior or key(row[3]) in prior:
            counts["prior_text"] += 1
            continue
        unique.setdefault(signature, row)
    counts["unique_templates"] = len(unique)

    seen, candidates = set(), []
    for signature, row in unique.items():
        body = key(row[3])
        if repeats(body, prior) or repeats(signature, prior):
            counts["near_prior"] += 1
            continue
        if repeats(body, seen) or repeats(signature, seen):
            counts["near_within"] += 1
            continue
        seen.add(signature)
        if body:
            seen.add(body)
        candidates.append(row)

    # Apply additional overlap checks after deduplication so removing one
    # wording cannot reintroduce a close variant of it from another alert.
    selected = []
    for alert_id, effect, header, body, created, modified, facilities in candidates:
        signature = key(body)
        if any(min(len(signature), len(s)) >= 20 and (s in signature or signature in s)
               for s in bodies):
            counts["embedded"] += 1
            continue
        if signature:
            bodies.add(signature)
            ordered = sentence_key(body)
            if repeats(ordered, sentences):
                counts["reordered"] += 1
                continue
            sentences.add(ordered)
        selected.append(dict(id=str(alert_id), lift=None, text=join(header, body),
                             header=header, description=body, effect_detail=effect,
                             facility_ids=facilities or [], created=created, modified=modified))
    counts["selected"] = len(selected)
    return selected, dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--check", action="store_true", help="verify the frozen study file")
    args = parser.parse_args()
    rows, counts = sample(args.archive)
    print(json.dumps(counts, sort_keys=True))
    if args.check:
        body = (DATA / "real-whole.json").read_bytes().replace(b"\r\n", b"\n")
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
        print("Header only:", sum(not r["description"] for r in study))
        print("ID counts:", dict(Counter(len(r["expected"]) for r in study)))
        print("SHA-256 (LF):", hashlib.sha256(body).hexdigest())


if __name__ == "__main__":
    main()
