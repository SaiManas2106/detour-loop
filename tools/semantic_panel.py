"""Select the frozen operator questions. No model import or inference in selection."""
import hashlib
from html import unescape
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evidence_check import assess
from tools import faq_probe, shift_audit, wide_eval

SOURCES = {
    "leduc": "https://www.leduc.ca/residents/leduc-transit/transit-faq",
    "ctr": "https://etix-faqs.ctrail.com/",
    "steamship": "https://www.steamshipauthority.com/about/faqs",
    "coho": "https://www.cohoferry.com/faqs",
}
PANEL = ROOT / "data/semantic-panel.json"
SIZE = 15
normalize = shift_audit.normalized
digest = faq_probe.digest
require = faq_probe.require


def plain(markup):
    markup = re.sub(r"<(?:script|style)\b[^>]*>.*?</(?:script|style)>", " ", markup, flags=re.S | re.I)
    markup = re.sub(r"</?(?:br|div|p|li|ul|ol|td|tr|hr|h\d)\b[^>]*>", " ", markup, flags=re.I)
    return " ".join(unescape(re.sub("<[^>]+>", "", markup)).split())


def blocks(site, raw):
    text = raw.decode("utf-8-sig")
    if site == "steamship":
        rows = re.findall(r'<a name="all-[^"]+"></a>\s*<h3>(.*?)</h3>(.*?)<div class="group return_to_top"', text, re.S)
    elif site == "ctr":
        rows = re.findall(r'<p><strong>(.*?)</strong>(.*?)</div>', text, re.S)
    else:
        heading, body = (("h5", "accordion--content") if site == "leduc" else ("div", "accordion-content"))
        key = "accordion--title" if site == "leduc" else "accordion-title"
        pieces = re.split(r'<'+heading+r' class="'+key+r'">', text)[1:]
        rows = []
        for piece in pieces:
            question, _, rest = piece.partition("</"+heading+">")
            _, marker, answer = rest.partition('<div class="'+body+'">')
            if not marker:
                continue
            depth = 1
            for tag in re.finditer(r"</?div\b[^>]*>", answer):
                depth += -1 if tag.group().startswith("</") else 1
                if depth == 0:
                    rows.append((question, answer[:tag.start()]))
                    break
    return [(plain(q), plain(a)) for q,a in rows]


def old_questions(directory):
    previous = shift_audit.previous()+list(shift_audit.capture.prepare()["questions"].values())
    old = faq_probe.load(directory)
    require({k: digest(json.dumps(v)) for k,v in old.items()} == faq_probe.TEXT, "Old FAQ text differs")
    prior = [row["query"] for row in previous]+[q for batch in old.values() for q,a in batch]
    require(len(prior) == 637, "Check the history")
    return sorted({digest(normalize(q)) for q in prior})


def read(site, directory):
    if directory is not None:
        return (Path(directory)/("faq79-"+site+".html")).read_bytes()
    url = SOURCES[site]
    request = urllib.request.Request(url, headers={"User-Agent": "DetourLoop/1.0 (public FAQ research)"})
    with urllib.request.urlopen(request, timeout=40) as response:
        require(response.geturl() == url and response.headers.get_content_type() == "text/html", "Unexpected page")
        raw = response.read(2400000)
    require(len(raw)<2400000, "Large page")
    return raw


def select(directory, prior):
    seen = set(prior)
    panel, contents = {}, {}
    for site in SOURCES:
        chosen, answers, skips = [], set(), []
        for pos, (q,a) in enumerate(blocks(site, read(site, directory)), 1):
            qid = digest(normalize(q))
            reason = None
            if "?" not in q or not a:
                reason = "heading or empty"
            elif qid in seen or a in answers:
                reason = "duplicate"
            elif len(q)>2048 or len(a)>4096:
                reason = "too long"
            if reason:
                skips.append([pos,reason])
                continue
            seen.add(qid)
            answers.add(a)
            chosen.append((pos,q,a))
            if len(chosen)==SIZE:
                break
        require(len(chosen)==SIZE, "Not enough questions at "+site)
        docs = {i: {"text": a} for i,(_,_,a) in enumerate(chosen)}
        rows = []
        for i,(pos,q,a) in enumerate(chosen):
            order = [row["id"] for row in wide_eval.bm25(q, docs)]
            decoy = next(k for k in order if k != i)
            checks = [assess(q, {"line": item["text"]}, ["line"]) for item in docs.values()]
            initial = assess(q, {k: item["text"] for k, item in docs.items()}, order[:2])
            extras = list(dict.fromkeys(k for label in initial.outside for k in initial.cues[label]))
            rows.append(dict(position=pos, q=digest(q), normalized=digest(normalize(q)), a=digest(a),
                             order=order, competitor=decoy, warnings=[j for j,c in enumerate(checks) if c.missing],
                             detail=bool(checks[0].cues), extras=extras, action=initial.action))
        panel[site] = dict(rows=rows, skips=skips)
        contents[site] = [(q,a) for _,q,a in chosen]
    return dict(sources=SOURCES, earlier=prior, panel=panel), contents


def loaded(directory):
    pinned = json.loads(PANEL.read_bytes())
    selection, contents = select(directory, pinned["earlier"])
    require(selection == pinned, "Source or selection changed. The original comparison stays frozen.")
    return contents


def collect(directory, output=PANEL):
    selected, _ = select(directory, old_questions(directory))
    with output.open("x", encoding="utf-8", newline="\n") as f:
        f.write('{"sources":'+json.dumps(SOURCES)+',\n"earlier":[\n')
        f.write(",\n".join(json.dumps(h) for h in selected["earlier"]))
        f.write('],\n"panel":{\n')
        pages = []
        for name, group in selected["panel"].items():
            print(name,len(group["rows"]), "questions, skipped", group["skips"])
            pages.append(json.dumps(name)+':{"skips":'+json.dumps(group["skips"])+',"rows":[\n'+
                         ",\n".join(json.dumps(r,separators=(",",":")) for r in group["rows"]) + "]}")
        f.write(",\n".join(pages)+"}}\n")
