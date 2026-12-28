"""Verify the frozen public DPP lift index against a separately indexed text view."""
from collections import Counter
import hashlib
from html import unescape
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT/"artifacts"
INDEX = ROOT/"data"/"station-index.json"
URL = "https://www.dpp.cz/cestovani/bezbarierove-cestovani/stav-vytahu-a-plosin"
LINK = re.compile(r'href="(/cestovani/bezbarierove-cestovani/metro/trasa-[abc]/[A-Za-z0-9-]+)"')
# Four pages were seen during discovery. Include a transfer and a platform lift
# in development, then select additional stations by name before opening guides.
SEEN = {"Petřiny","Nádraží Veleslavín","Pankrác","Budějovická","Můstek A+B","Strašnická"}
ROW = re.compile(r"(Výtah|Plošina) (?:OsV |nákladní )?(\d{3,4}) \(.+?\) je (mimo provoz|v provozu)(?: pouze .+)?$")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def clean(text):
    return " ".join(unescape(re.sub(r"<[^>]*>", "", text)).split())


def status(line):
    m = ROW.fullmatch(line)
    if not m:
        raise ValueError("Unrecognized status row")
    return "out" if m[3] == "mimo provoz" else "listed"


def build():
    raw = (LOCAL/"dpp23.html").read_bytes()
    cached = (LOCAL/"prague-indexed.txt").read_bytes()
    index = iter(cached.decode().splitlines())
    blocks = re.split(r'<div data-id="line-[^"]+" class="Liftlist-station ',raw.decode())[1:]
    stations = {}
    total = 0
    for block in blocks:
        link = LINK.search(block)[1]
        name = clean(re.search('data-text="(.*?)"',block)[1])
        slug = link.rsplit("/",1)[1]
        dev = name in SEEN or int(digest(name.encode())[:2],16)<42
        assets = []
        previous = None
        for match in re.finditer(r'<div class="Heading Heading--6"><strong>(.*?)</strong>|'
                                 r'<li class="Liftlist-item\b[^>]*>(.*?)</li>',block,re.S):
            source = clean(match[1] or match[2])
            other = next(index)
            if source.split(" je ")[0] != other.split(" je ")[0]:
                raise ValueError(f"Different station or description at {name}: {source} / {other}")
            if match[1]:
                previous = source
                continue
            if source == other == "bezbariérový přístup":
                continue
            row = ROW.fullmatch(source)
            if not row or not previous:
                raise ValueError(f"Invalid record at {name}")
            assets.append(dict(id=row[2],type="lift" if row[1]=="Výtah" else "platform",
                               direct=status(source),indexed=status(other)))
            total += 1
        if slug in stations:
            if (name,assets) != (stations[slug]["name"],stations[slug]["assets"]):
                raise ValueError("Transfer records disagree")
            stations[slug]["also"].append(link)
        else:
            stations[slug] = dict(name=name,slug=slug,path=link,also=[],development=dev,assets=assets)
    if next(index,None) is not None or not stations:
        raise ValueError("Partial capture")
    return dict(url=URL,direct_sha256=digest(raw),indexed_text_sha256=digest(cached),
                direct_saved_utc="2026-12-28T21:34:43Z",event_times_known=False,
                listings=len(blocks),equipment_rows=total,stations=list(stations.values()))


def validate(data):
    stations = data["stations"]
    if len({s["slug"] for s in stations}) != len(stations):
        raise ValueError("Station repeated")
    counts = Counter()
    seen = set()
    for s in stations:
        if s["development"] != (s["name"] in SEEN or int(digest(s["name"].encode())[:2],16)<42):
            raise ValueError("Changed station partition")
        for r in s["assets"]:
            if r["type"] not in ("lift","platform") or not re.fullmatch(r"\d{3,4}",r["id"]):
                raise ValueError("Unexpected equipment")
            key = s["slug"],r["type"],r["id"]
            if key not in seen:
                counts[r["type"]] += 1
                seen.add(key)
            counts["entries"] += 1+len(s["also"])
    if counts["entries"] != data["equipment_rows"]:
        raise ValueError("Wrong number of index rows")
    return counts


if __name__ == "__main__":
    data = build()
    counts = validate(data)
    if "--record" in sys.argv:
        with INDEX.open("x", encoding="utf-8",newline="\n") as f:
            json.dump(data,f,indent=2)
            f.write("\n")
    if json.loads(INDEX.read_bytes()) != data:
        raise ValueError("Index changed")
    print(len(data["stations"]),counts)
