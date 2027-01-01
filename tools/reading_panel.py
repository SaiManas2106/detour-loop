"""Recover the first four qualifying passenger FAQ sources. No approval or publication."""
import gzip
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from citation_watch import digest
from tools import complete_eval as last, alignment_panel as previous
from tools.complete_history import known_sites, domains
from tools.complete_eval import panel, require, choose, main, earlier
from tools import coverage_eval as cpu

DATA = ROOT / "data"
PANEL = DATA / "reading-order-sources.json"
KEY = DATA / "reading-order-key.json"
SITES = {
    "air": "https://www.anacortesairportshuttle.com/faqs/",
    "conway": "https://www.conwayscenic.com/frequently-asked-questions/",
    "durango": "https://durangotrain.com/faqs/",
    "gold": "https://goldrunner.com/faqs/"
}
HEADERS = {
    "air": (r'<div class="q">\s*<h3>(.*?)</h3>', None),
    "beast": (r'<span class="wp-block-accordion-heading__toggle-title">(.*?)</span>', r'<div [^>]*class="wp-block-accordion-panel[^"]*"[^>]*>'),
    "bus": (r'<div class="accordion-panel-heading">\s*<h3>(.*?)</h3>', r'<div class="accordion-panel-content"[^>]*>'),
    "conway": (r'<p[^>]*>\s*<(?:b|strong)>((?:[^<>]|</?em>)+\?)(?:<br[^>]*>\s*)?</(?:b|strong)>', None),
    "durango": (r'<a class="el-title uk-accordion-title"[^>]*>(.*?)</a>', r'<div class="uk-accordion-content">'),
    "gold": (r'<a [^>]*class="fl-accordion-button-label"[^>]*>(.*?)</a>', r'<div class="fl-accordion-content [^>]*>'),
}
PINS = {
    "aligned_evidence.py": "5a5df2b67b86e75e108bcba6bb917d579ce9b7bebd29b8b7b93fdccc6cc7836b",
    "reading_order.py": "0322387325632bb2032a84c2b342316cbbf0dec5a1cd6ce8f622ed122359e24d",
    "docs/reading-order-plan.md": "6205ee537eba8329ec70c356c4f99af70d486d9a783e9c14f76632b22fb5c429",
    "data/reading-order-key.json": "15de861971d18808fe23bbc8882132c206571882596f52c1a6058354b1aa7c8f",
    "data/reading-order-sources.json": "c47c43ca122fa02d465f8a3f3c3f6ad64fd68c06266daea56db9fefc4505f66d",
    "tools/alignment_panel.py": "a1dd8b0f897015144a4dfe7087ce3527b782f650a1a8df258ce5352f05faa344",
    "passage_support.py": "a956ad8677bb0e8ec7f2a9d3aebe61e8c9d8107366702dc6e5ead86945cb00c2"
}


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq109-"+site+".html")).read_bytes()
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
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    title, content = HEADERS[site]
    heads = list(re.finditer(title, text, re.S))
    for ix, head in enumerate(heads):
        q = panel.older.plain(head[1])
        q = re.sub(r"^(?:\d+[.)]|Q[:;.])\s+", "", q)
        if "?" not in q:
            continue
        chunk = text[head.end():heads[ix+1].start() if ix+1 < len(heads) else None]
        if content is None:
            if ix+1 == len(heads):
                require("</div>" in chunk or "</details>" in chunk, "Missing end of FAQ")
            chunk = re.split(r"</div>|</details>|</article>|<h[123]\b|<button\b|<hr\b", chunk, maxsplit=1)[0]
            yield ix+1, q.replace("\u200b", "").strip(), re.sub(r"^(?:A[:.;]|Answer\s*[-—–])\s*", "", panel.older.plain(chunk).replace("\u200b", "").strip())
            continue
        start = re.search(content, chunk)
        require(start is not None, "Missing answer block at "+site+" "+str(ix+1))
        inside = chunk[start.end():]
        wrapper = re.match(r"<(\w+)", start[0])[1]
        depth = 1
        for tag in re.finditer(r"</?"+wrapper+r"\b[^>]*>", inside, re.I):
            depth += -1 if tag[0].startswith("</") else 1
            if depth == 0:
                answer = inside[:tag.start()]
                reply = panel.older.plain(answer).replace("\u200b", "").strip()
                yield ix+1, q, re.sub(r"^A[:.]\s+", "", reply)
                break
        require(depth == 0, "Unclosed content at "+site)



def history(folder):
    seen = previous.history(folder)
    pages, _ = previous.locked()
    for site, batch in pages["panel"].items():
        for (q, _), row in zip(previous.restore(site, batch, folder), batch["rows"], strict=True):
            seen.normalized.add(row["normalized"])
            seen.append(q)
    return seen


def exclusions():
    studies = (earlier.gap, earlier.single, earlier.coverage, earlier.policy, earlier.chain,
               earlier.form, earlier.first, earlier.second, last.sufficiency_eval, last.last, last, previous.previous.previous.previous, previous.previous.previous, previous.previous, previous)
    excluded = set()
    for study in studies:
        data = json.loads(study.PANEL.read_bytes())
        excluded.update(earlier.fingerprints(data, ("q", "a", "rival", "another")))
    return excluded


def screen(batch, rows, excluded):
    keep, records, removed = [], [], []
    for r, pair in zip(batch["rows"], rows, strict=True):
        if any(r[k] in excluded for k in ("q", "a", "rival", "another")):
            removed.append(r["position"])
            batch["counts"][r["group"]] -= 1
        else:
            keep.append(pair)
            records.append(r)
    batch.update(rows=records, repeated=removed)
    return batch, keep, len(records) >= 5 and batch["counts"]["focus"] >= 2


def locked():
    main.pinned(PINS)
    old = known_sites()
    for study in (previous, previous.previous, previous.previous.previous, previous.previous.previous.previous, last):
        old |= domains({u: u for u, _ in json.loads(study.PANEL.read_bytes())["search"]})
    require(len(old) == 394 and not domains(SITES) & old, "Repeated website")
    pages = main.validate(json.loads(PANEL.read_bytes()), SITES, set())
    key = json.loads(KEY.read_bytes())
    require([s for _, s in pages["search"] if s in SITES] == list(SITES), "Site order changed")
    excluded = exclusions()
    for s, b in pages["panel"].items():
        rows = key["triples"][s]
        require(len(rows) == len(b["rows"]) >= 5 and b["counts"]["focus"] >= 2
                and all(re.fullmatch("[DIU]{3}", x) for x in rows), "Bad labels")
        require(all(rows[i-1][j-1] == "D" for i, j in key["indirect"][s]), "Bad indirect evidence")
        require(all(r[k] not in excluded for r in b["rows"] for k in ("q","a","rival","another")),
                "Repeated question or source")
    return pages, key


def restore(site, batch, folder):
    """Check all public text fingerprints. Never silently sample replacement questions."""
    source = {ix: (q, a) for ix, q, a in extract(site, fetch(site, folder))}
    result = []
    for r in batch["rows"]:
        q = source[r["position"]][0]
        texts = [source[r[col]][1] for col in ("position", "rival_position", "another_position")]
        require([panel.digest(s) for s in (q, *texts)] == [r[k] for k in ("q", "a", "rival", "another")],
                "Source drift at "+site)
        result.append((q, texts))
    return result



def public(folder=None):
    pages, _ = locked()
    seen = history(folder) if folder is not None else None
    batch = {}
    excluded = exclusions()
    for site, b in pages["panel"].items():
        if seen is not None:
            current, rows, accepted = choose(extract(site, fetch(site, folder)), seen)
            current, rows, eligible = screen(current, rows, excluded)
            require(accepted and eligible and b == current, "Different selection at " + site)
        else:
            rows = restore(site, b, None)
        for i, (q, texts) in enumerate(rows, 1):
            batch[f"{site}.{i}"] = q, texts
    require(len(batch) == 40, "Changed panel")
    return batch


def score(batch, models):
    from aligned_evidence import Alignment
    from answerability import Reader
    from passage_judge import Judge
    from semantic_review import Verifier
    verifier, span, judge = Verifier.open(models), Reader(models), Judge(models)
    encoder = Alignment(models)
    records = {}
    for key, (question, texts) in batch.items():
        scores = verifier.scores(question, dict(enumerate(texts)))
        records[key] = dict(input=digest([question, texts]), scores=[list(scores[i]) for i in range(len(texts))],
                            margins=[span(question, text) for text in texts],
                            checks=[judge(question, text) for text in texts],
                            alignment=encoder.read(question, texts))
    return records
