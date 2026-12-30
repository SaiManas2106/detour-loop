"""Inspect the second set of public service-alert captures before any prediction."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import shift_feeds as first

IDS = tuple("mdb-" + n for n in
            "1423 1541 1606 1639 1645 1774 1967 2029 2105 2215 2369 2384 2613 2849 3472 3688".split())
MANIFEST = first.INDEX.with_name("alert-search.json")
TERMS = re.compile(r"lift|eleva[td]|ascens|aufzug|aufzüg|asans|ascen[ds]or|winda|windy|windzie|windę|windą|"
                   r"windach|dźwig|keltuv|лифт|асансьор|🛗|igogail", re.I)
PARIS = (
    ("single", r"1 ascenseur hors service", r"1 ascenseur sur \d+ est"),
    ("all", r"Tous les ascenseurs sont hors service", r"Tous les ascenseurs de cette station sont"),
    ("multiple", r"\d+ ascenseurs sur \d+ hors service", r"\d+ ascenseurs sur \d+ sont"),
)
LANDMARK = {"shared-eastbound": "eastbound stop", "known-spui": "Grote Markt"}


def eligible(path):
    if sha256(path.read_bytes()).hexdigest() != first.CATALOG:
        raise ValueError("Check original catalog")
    with path.open(encoding="utf-8-sig", newline="") as src:
        pool = [r["id"] for r in csv.DictReader(src) if r["data_type"] == "gtfs_rt"
                and "sa" in r["entity_type"].split("|") and r["status"] == "active"
                and r["urls.authentication_type"] == "0" and r["urls.direct_download"].startswith("https://")
                and "?" not in r["urls.direct_download"]]
    if (len(pool) != 272 or set(first.IDS) & set(IDS)
            or any(pool.count(key) != 1 for key in IDS)):
        raise ValueError("Check pool, feed selection and prior overlaps")


def screen(rows):
    seen, texts, selected = set(), set(), []
    for key, effect, variants in rows:
        if key in seen or not variants:
            raise ValueError("Missing wording or duplicate alert ID")
        seen.add(key)
        texts.update(variants)
        if effect == "ACCESSIBILITY_ISSUE" or any(
                first.WORDS.search(text) or first.feed.LIFT.search(text) or TERMS.search(text)
                for text in variants):
            selected.append((key, variants))
    return len(texts), selected


def family(feed, key, text):
    # Eligibility review only. Never change the input or pass a tag to the reader.
    if feed == "mdb-1541" and key == "86755":
        return "shared-eastbound"
    if feed == "mdb-1645" and key.startswith("KV15:HTM:"):
        return "known-spui"
    if feed == "mdb-3472" and key.startswith("elevator_station_"):
        title, _, body = text.partition("\n")
        for group, head, lead in PARIS:
            end = "" if group == "all" else " dans cette station"
            if (re.fullmatch(head + r" — .+", title)
                    and re.fullmatch(lead + " actuellement hors service" + end + r"\.", body)):
                return "count-" + group
    raise ValueError("Unreviewed case needs an eligibility decision before inference")


def audit(folder):
    eligible(folder / "mobility60.csv")
    feeds, cases, texts = [], [], {}
    for key in IDS:
        path = folder / "alert61" / (key + ".pb")
        meta = json.loads(path.with_suffix(".json").read_bytes())
        if key != meta["id"]:
            raise ValueError("Wrong download receipt")
        info = dict(id=key, retrieved=meta["at"])
        feeds.append(info)
        if "error" in meta:
            if key != "mdb-1423" or meta["status"] != 403 or path.exists():
                raise ValueError("Different capture status")
            info.update(failure=403)
            continue
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != meta["sha256"]:
            raise ValueError("Feed changed")
        entities, rows = first.alerts(key, raw)
        variants, selected = screen(rows)
        info.update(sha256=meta["sha256"], entities=entities, alerts=len(rows),
                    distinct_texts=variants, selected=len(selected))
        for event, renderings in selected:
            text, = renderings
            digest = sha256(text.encode()).hexdigest()
            if digest in texts:
                raise ValueError("Repeated wording needs review")
            texts[digest] = text
            label = family(key, event, text)
            case = dict(feed=key, digest=digest, family=label, replacement=[], affected=[])
            if label in LANDMARK:
                marker = LANDMARK[label]
                if text.count(marker) != 1:
                    raise ValueError("Check landmark occurrence")
                start = text.index(marker)
                case["landmark"] = [start, start + len(marker)]
            cases.append(case)
    return dict(feeds=feeds, cases=cases), texts


def summary(data):
    if [r["id"] for r in data["feeds"]] != list(IDS):
        raise ValueError("Changed feed list")
    return {field: sum(r.get(field, 0) for r in data["feeds"])
            for field in ("entities", "alerts", "distinct_texts", "selected")}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    opt = cli.parse_args()
    saved = json.loads(MANIFEST.read_bytes())
    if opt.captures and saved != audit(opt.captures)[0]:
        raise ValueError("Source screen changed")
    print("Fixed alert search", summary(saved))
