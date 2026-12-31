"""Rebuild condition benchmarks from fixed inputs. Store fingerprints, never raw third-party answers."""
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import semantic_panel as older, review_question as rq, wide_eval

DATA = ROOT / "data"
PANEL = DATA / "condition-panel.json"
QUESTIONS = DATA / "condition-cases.json"
KEY = DATA / "condition-key.json"
SITES = {
    "metro": "https://www.valleymetro.com/resources/faq",
    "akron": "https://www.yourmetrobus.org/metro-riding-faqs.aspx",
    "chicago": "https://chicagounionstation.com/information/faq",
    "t3": "https://www.t3transit.ca/faq?lang=en"
}
SIZE = 15
require = older.require
digest = older.digest
SELECT = {
    "metro": (r'class="faq_question"><div[^>]*>(.*?)</div>', r'<div[^>]*class="faq_answer">'),
    "akron": (r'<h3><a href="#">(.*?)</a></h3>', r'<div>'),
    "t3": (r'<h3[^>]*data-hook="title">(.*?)</h3>', r'<div[^>]*data-hook="accordion-item-content"[^>]*>'),
    "chicago": (r'<span\s+class="accordion__header-text">(.*?)</span>', r'<div\s+class="accordion__body js-accordion-body">'),
}


def extract(site, raw):
    text = raw.decode("utf-8-sig")
    text = re.sub(r"<(?:script|style|svg)\b[^>]*>.*?</(?:script|style|svg)>", "", text, flags=re.S | re.I)
    title, content = SELECT[site]
    heads = list(re.finditer(title, text, re.S))
    for ix, head in enumerate(heads):
        q = older.plain(head[1])
        if "?" not in q:
            continue
        chunk = text[head.end():heads[ix+1].start() if ix+1 < len(heads) else None]
        start = re.search(content, chunk)
        if not start:
            continue
        inside = chunk[start.end():]
        depth = 1
        for tag in re.finditer(r"</?div\b[^>]*>", inside, re.I):
            depth += -1 if tag[0].startswith("</") else 1
            if depth == 0:
                yield ix+1, q, older.plain(inside[:tag.start()]).replace("\u200b", "").strip()
                break


def prior():
    panel = json.loads(older.PANEL.read_bytes())
    known = set(panel["earlier"]) | {r["normalized"] for rows in panel["panel"].values() for r in rows["rows"]}
    known.update(digest(older.normalize(q)) for q, _ in rq.examples().values())
    require(len(known) == 714, "Check the previous questions")
    return known


def load(site, folder):
    if folder is not None:
        return (Path(folder)/("faq80-"+site+".html")).read_bytes()
    request = urllib.request.Request(SITES[site], headers={"User-Agent": "DetourLoop/1.0 (public FAQ research)"})
    with urllib.request.urlopen(request, timeout=40) as response:
        require(response.geturl() == SITES[site] and response.headers.get_content_type() == "text/html", "Unexpected page")
        raw = response.read(2400000)
    require(len(raw) < 2400000, "Large page")
    return raw


def select(folder):
    known = prior()
    records, sources = {}, {}
    for site in SITES:
        seen, rows, answers, skips = set(), [], [], []
        for pos, q, a in extract(site, load(site, folder)):
            key = digest(older.normalize(q))
            reason = ("duplicate question" if key in known else "duplicate answer" if a in seen
                      else "empty" if not a else "long" if len(q)>2048 or len(a)>4096 else None)
            if reason:
                skips.append([pos, reason])
                continue
            known.add(key)
            seen.add(a)
            rows.append(dict(position=pos, q=digest(q), a=digest(a), normalized=key))
            answers.append((q,a))
            if len(rows) == SIZE:
                break
        require(len(rows) == SIZE, "Incomplete "+site)
        pool = {i: {"text": a} for i, (_, a) in enumerate(answers)}
        for i, (q, _) in enumerate(answers):
            order = [item["id"] for item in wide_eval.bm25(q, pool)]
            rows[i]["alternative"] = next(k for k in order if k != i)
        records[site] = dict(rows=rows, skips=skips)
        sources[site] = answers
    return dict(sources=SITES, panel=records), sources
