"""Reconstruct the separate discount study or recount the recorded decisions without network access."""
import gzip
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import fare_eval as primary
from tools.discount_panel import earlier, sample

panel, require = primary.panel, primary.require

PANEL = panel.DATA / "discount-panel.json"
KEY = panel.DATA / "discount-key.json"
RECORD = panel.DATA / "discount-scores.json"
SITES = {
    "airt": "https://www.airtrain.com.au/contact-us/frequently-asked-questions/",
    "gotri": "https://gotriangle.org/faqs/",
    "trail": "https://trailways.ca/faq/fares-discounts-ticketing-rules/",
    "simply": "https://www.simplygo.com.sg/faqs/cards-and-charms/simplygo/simplygo-concession-cards/"
}
SELECT = {
    "airt": (r'<span class="pp-accordion-title-text">(.*?)</span>', r'<div [^>]*class="pp-accordion-tab-content"[^>]*>'),
    "gotri": (r'<a class="fl-accordion-button-label"[^>]*>(.*?)</a>', r'<div [^>]*class="fl-accordion-content[^"]*"[^>]*>'),
    "trail": (r'<span class="[^"]*_question">(.*?)</span>', r'<div class="[^"]*_answer">'),
    "simply": (r'<h5 class="m-0">(.*?)</h5>', r'<div class="accordion-body[^"]*">'),
}


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq84-"+site+".html")).read_bytes()
    request = urllib.request.Request(SITES[site], headers={"User-Agent": "DetourLoop/1.0 (public FAQ research)"})
    with urllib.request.urlopen(request, timeout=40) as response:
        require(response.geturl() == SITES[site] and response.headers.get_content_type() == "text/html", "Unexpected page")
        raw = response.read(2400000)
    require(len(raw) < 2400000, "Large page")
    return raw


def extract(site, raw):
    if raw.startswith(b"\x1f\x8b"):
        with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
            raw = stream.read(2400000)
        require(len(raw) < 2400000, "Large compressed page")
    text = re.sub(r"<(script|style|svg)\b[^>]*>.*?</\1\s*>", "", raw.decode("utf-8-sig"), flags=re.I | re.S)
    title, content = SELECT[site]
    heads = list(re.finditer(title, text, re.S))
    for ix, head in enumerate(heads):
        q = panel.older.plain(head[1])
        q = re.sub(r"^\d+[.)]\s+", "", q)
        if "?" not in q:
            continue
        chunk = text[head.end():heads[ix+1].start() if ix+1 < len(heads) else None]
        start = re.search(content, chunk)
        require(start is not None, "Missing answer block at "+site+" "+str(ix+1))
        inside = chunk[start.end():]
        depth = 1
        for tag in re.finditer(r"</?div\b[^>]*>", inside, re.I):
            depth += -1 if tag[0].startswith("</") else 1
            if depth == 0:
                yield ix+1, q, panel.older.plain(inside[:tag.start()]).replace("\u200b", "").strip()
                break
        require(depth == 0, "Unclosed content at "+site)


def select(folder):
    history, records, sources = earlier(), {}, {}
    for site in SITES:
        record, pairs, new = sample(extract(site, fetch(site, folder)), history)
        require(record["pool"] >= 8 and record["counts"]["focus"] >= 3, "Insufficient coverage at "+site)
        history.update(new)
        records[site], sources[site] = record, pairs
    return dict(sources=SITES, panel=records), sources


def locked():
    primary.pinned({
        "tools/fare_eval.py": "0be764f475845bf74dc9ec382e7550eaa3f555cd7d53090a1114769059823ad8",
        "tools/discount_panel.py": "d3114a93f8f9a05e620199f71d310df3d7bcca955c55a01a25b0d6121c0989e3",
        "data/discount-key.json": "299f8124478d2558c35bb1cd7f9cf2a1fc88bff13e31292d71f76aac0819ede0",
        "data/discount-panel.json": "5f531685331e114def0d7f715f534f43993b5c3b809b453d971b41500e97d021",
    })
    return primary.validate(json.loads(PANEL.read_bytes()), SITES, earlier())


if __name__ == "__main__":
    primary.evaluate(locked(), select, KEY, RECORD, __doc__)
