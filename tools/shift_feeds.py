"""Recount the locked feed search locally, without running a language model."""
import argparse
import csv
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import feed_review as feed

IDS = ("mdb-1428", "mdb-2694", "mdb-3197", "mdb-3447", "mdb-2338", "mdb-2599",
       "tdg-82677", "tdg-83027", "tdg-83406", "tdg-83902")
INDEX = ROOT / "data" / "relations" / "shift-feeds.json"
SOURCE = "tdg-83902"
CATALOG = "4debb1f37c63f8eabee60ea0471b8c5251d6eb5a11e8e85ab2a7a695c132a21e"
WORDS = re.compile(r"\b(?:wind(?:a|y|zie|ę|ą|ach|ami|om|o)?|d[źz]wig\w*|ascen\w*|[ée]l[ée]vateur\w*|"
                   r"elevat\w*|lift\w*|aufz[uü]g\w*|monte.charges?)\b|🛗", re.I)


def catalog(path):
    if sha256(path.read_bytes()).hexdigest() != CATALOG:
        raise ValueError("Check catalog capture")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    alerts = [r for r in rows if r["data_type"] == "gtfs_rt" and "sa" in r["entity_type"].split("|")]
    pool = [r for r in alerts if r["is_official"] == "True" and r["status"] == "active"
            and r["urls.authentication_type"] == "0" and r["urls.direct_download"].startswith("https://")
            and "?" not in r["urls.direct_download"]]
    if sorted(r["id"] for r in pool if r["id"] in IDS) != sorted(IDS):
        raise ValueError("Changed feed selection")
    return [len(rows), len(alerts), len(pool)]


def alerts(key, raw):
    if key == "mdb-1428":
        # Texas returns an array. Read only the alert's public fields.
        rows = json.loads(raw)
        return len(rows), [(r["id"], r["effect"], [r["headerText"] + "\n" + r["descriptionText"]]) for r in rows]
    obj = feed.decode(raw, True)
    entities = obj.get("entity", [])
    # Retain all alert entities even in mixed vehicle and trip feeds.
    selected = [r for r in entities if "alert" in r]
    _, renderings = feed.parse(dict(header=obj["header"], entity=selected))
    if len(renderings) != len(selected):
        raise ValueError("Repeated alert ID")
    return len(entities), [(r["id"], r["alert"].get("effect"), renderings[r["id"]]) for r in selected]


def passage(s):
    head, body = s.split("\n", 1)
    return head.strip() + "\n" + " ".join(unescape(re.sub(r"<[^>]+>", " ", body)).split())


def screen(key, raw):
    total, rows = alerts(key, raw)
    selected, texts, seen = {}, set(), set()
    for ident, effect, variants in rows:
        if ident in seen or not variants:
            raise ValueError("Missing wording or duplicate ID")
        seen.add(ident)
        texts.update(variants)
        if effect == "ACCESSIBILITY_ISSUE" or any(WORDS.search(s) or feed.LIFT.search(s) for s in variants):
            selected[ident] = variants
    record = dict(id=key, sha256=sha256(raw).hexdigest(), entities=total, alerts=len(rows),
                  distinct_texts=len(texts), candidates=list(selected))
    return record, selected


def audit(folder):
    census = dict(catalog=catalog(folder / "mobility60.csv"), feeds=[])
    for key in IDS:
        path = folder / "shift60" / (key + ".pb")
        meta = json.loads(path.with_suffix(".json").read_bytes())
        row, selected = screen(key, path.read_bytes())
        if key != meta["id"] or row["sha256"] != meta["sha256"]:
            raise ValueError("Changed download")
        census["feeds"].append(dict(row, retrieved=meta["at"]))
    return census


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path, help="Recount the catalog and original reports with GTFS bindings")
    opts = cli.parse_args()
    saved = json.loads(INDEX.read_bytes())
    if opts.captures and saved != audit(opts.captures):
        raise ValueError("Recheck totals and eligibility")
    print("Catalog, service alerts, eligible feed pool", *saved["catalog"])
    for row in saved["feeds"]:
        print(row["id"], row["entities"], row["alerts"], row["distinct_texts"], len(row["candidates"]))
    for label in ("entities", "alerts", "distinct_texts", "candidates"):
        print(label, sum(len(r[label]) if label == "candidates" else r[label] for r in saved["feeds"]))
