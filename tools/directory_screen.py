"""Recount the remaining catalog feeds and identify language fields. No model calls."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import copy_sources as old

INDEX = old.INDEX.with_name("directory-screen.json")
LABELS = INDEX.with_name("notice-languages.json")
SOURCE = "mdb-1603"
POOL = "7f54495e27a7b8a52261be9670b45031f0ee0699a9d55e43184eb34ec1a18837"
EXTRA = re.compile(r"エレ(?:ベ|ヴェ)[ー‐-]?タ|昇降機|リフト|エレベ|(?:^|[^a-z])(?:elv|ev)(?![a-z])|"
                   r"felvon[oó]|лифт|keltuv|ліфт|výtah|elevaci[oó]n|elevadora|ascensor|elevator|"
                   r"élévateur|aufzu|ascenseur", re.I)


def selected(text):
    normalized = unicodedata.normalize("NFKC", text)
    return any(pat.search(normalized) for pat in (old.previous.first.WORDS, old.previous.first.feed.LIFT,
                                                  old.previous.TERMS, old.MORE, EXTRA))


def digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def check_ids(keys):
    ids = list(keys)
    if len(set(ids)) != 223 or len(ids) != 223 or "mdb-2424" in ids or (
            digest("\n".join(sorted([*ids, "mdb-2424"]))) != POOL):
        raise ValueError("Check feed coverage against aafcd36")


def sources(catalog):
    old.previous.eligible(catalog)
    prior = set(old.feed_ids() + list(old.previous.IDS) + list(old.previous.first.IDS))
    with catalog.open(encoding="utf-8-sig", newline="") as stream:
        pool = {r["id"]: r["urls.direct_download"] for r in csv.DictReader(stream)
                if r["data_type"] == "gtfs_rt" and "sa" in r["entity_type"].split("|")
                and r["status"] == "active" and r["urls.authentication_type"] == "0"
                and r["urls.direct_download"].startswith("https://") and "?" not in r["urls.direct_download"]}
    if pool.pop("mdb-2424") != pool["tld-4437-sa"]:
        raise ValueError("Changed duplicate")
    keys = sorted(pool.keys() - prior)
    check_ids(keys)
    if len(set(pool.values())) != len(pool):
        raise ValueError("Repeated feed address")
    return keys


def read(raw):
    from google.transit.gtfs_realtime_pb2 import FeedMessage
    message = FeedMessage.FromString(raw)
    if not message.IsInitialized():
        raise ValueError("Incomplete GTFS snapshot")
    return message


def screen(message):
    from google.protobuf.json_format import MessageToDict
    feed = old.previous.first.feed
    ids, unique, matches = Counter(), set(), []
    blank = 0
    for i, entity in enumerate(message.entity):
        if not entity.HasField("alert"):
            continue
        ids[entity.id] += 1
        alert = entity.alert
        fields = list(feed.renderings(MessageToDict(alert)))
        unique.update(fields)
        blank += int(not fields)
        if alert.Effect.Name(alert.effect) == "ACCESSIBILITY_ISSUE" or any(map(selected, fields)):
            matches.append([i, [digest(t) for t in fields]])
    return dict(entities=len(message.entity), alerts=ids.total(), repeated=ids.total() - len(ids),
                blank=blank, distinct=len(unique), matches=matches)


def audit(folder):
    source = folder / "dir65"
    rows = []
    for key in sources(folder / "mobility60.csv"):
        path = source / (key + ".pb")
        receipt = json.loads(path.with_suffix(".json").read_bytes())
        if key != receipt["id"] or (receipt["status"] == "download") != path.exists():
            raise ValueError("Check receipt for " + key)
        row = dict(id=key, at=receipt["at"], status=receipt["status"])
        rows.append(row)
        if not path.exists():
            continue
        raw = path.read_bytes()
        row["capture"] = sha256(raw).hexdigest()
        if row["capture"] != receipt["sha256"] or len(raw) != receipt["size"]:
            raise ValueError("Changed capture")
        if not raw:
            row["status"] = "zero bytes"
        elif raw.lstrip().lower().startswith(b"<!doctype html"):
            row["status"] = "HTML"
        else:
            row.update(screen(read(raw)))
    return rows


def totals(rows):
    check_ids(row["id"] for row in rows)
    stats = Counter()
    for row in rows:
        stats["downloaded"] += int("capture" in row)
        if row["status"] != "download":
            if "matches" in row or "alerts" in row:
                raise ValueError("Failure counted as an observation")
            continue
        hits = row["matches"]
        positions = [pos for pos, _ in hits]
        if (row["entities"] < row["alerts"] or row["alerts"] < len(hits)
                or sorted(set(positions)) != positions or any(not 0 <= p < row["entities"] for p in positions)
                or any(not re.fullmatch("[a-f0-9]{64}", s) for _, refs in hits for s in refs)):
            raise ValueError("Check selected alert occurrences")
        stats.update(readable=1, empty=int(not row["alerts"]), feeds_with_matches=int(bool(hits)),
                     selected=len(hits), variants=sum(len(refs) for _, refs in hits))
        stats.update({k: row[k] for k in ("entities", "alerts", "distinct", "repeated", "blank")})
    return dict(stats)


def fields(folder, rows):
    raw = (folder / "dir65" / (SOURCE + ".pb")).read_bytes()
    source, = [r for r in rows if r["id"] == SOURCE]
    if sha256(raw).hexdigest() != source["capture"]:
        raise ValueError("Wrong language sample")
    for pos, entity in enumerate(read(raw).entity):
        if not entity.HasField("alert"):
            continue
        values = []
        for field in (entity.alert.header_text, entity.alert.description_text):
            items = {t.language: t.text for t in field.translation}
            if len(items) != len(field.translation) or any(not s.strip() for s in items.values()):
                raise ValueError("Ambiguous language pairing")
            values.append(items)
        head, body = values
        if re.search(r"\belevators?\b", head.get("en", ""), re.I):
            yield pos, entity.id, head, body


def saved():
    data = INDEX.read_bytes().replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != "38e6da273d1475bb8b6f562e3092e431932dda1dd6c6d4659ddce6bf299a4633":
        raise ValueError("Compare the original receipt summary")
    return json.loads(data)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    args = cli.parse_args()
    rows = saved()
    if args.captures and audit(args.captures) != rows:
        raise ValueError("Different feed evidence")
    print(totals(rows))
