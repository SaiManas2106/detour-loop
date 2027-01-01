"""Inputs and offline signals for two distinct evidence tests. No approval or publication."""
import gzip
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from citation_search import rank
from citation_watch import digest
from tools import complete_eval as last, witness_capture as capture
from tools.complete_history import known_sites, domains
from tools.complete_eval import panel, require, choose, main, earlier
from tools import coverage_eval as cpu

DATA = ROOT / "data"
PANEL = DATA / "witness-sources.json"
KEY = DATA / "witness-faq-key.json"
RESULT = DATA / "witness-run.json"
SITES = {
    "staffa": "https://staffatours.com/faq/",
    "rail": "https://qpsr.org/about/faq/",
    "alps": "https://alpsholidaytransfers.com/faqs",
    "malta": "https://www.imaltaboattrips.com/frequently-asked-questions/"
}
HEADERS = {
    "staffa": (r'<a class="elementor-toggle-title"[^>]*>(.*?)</a>', r'<div id="elementor-tab-content-[^>]+>'),
    "rail": (r'<p>\s*(Q\..*?)</p>', None),
    "loch": (r'<div class="e-n-accordion-item-title-text">(.*?)</div>', r'<div\s+[^>]*role="region"[^>]*>'),
    "alps": (r'<div class="title">(.*?)</div>', r'<div class="accordion_content">'),
    "isle": (r'<h3 [^>]+>(.*?)</h3>', None),
    "malta": (r'<div class="head-question">(.*?)</div>', r'<div class="content-question">')
}
PINS = {
    "sentence_witness.py": "6846ae82143eb3aa43d453b5f871f8a1178aafe453385de86f131e12837f0b99",
    "data/witness-sources.json": "11548482a157b96c5f33e86133444b8b615b43540b533334a7a26cf1900028be",
    "data/witness-faq-key.json": "6ecc29792ee7e98dd75f3809f1cf258a8a1e3a4138dfdb4ba2a7d95d3ee5a24d",
    "data/witness-questions.json": "04e1407e60fbdf6e96bc5cf734ff5f05e1af39ddb658443a26dfdc1dccf2fbf7",
    "data/witness-key.json": "1194ee7b7865ca879fd15a7d1e5ea86d38c323499a3eaa9a72b23724f848745e",
    "data/witness-run.json": "4b8b18c6103934c8f508793ff114a163145d4914f9588396e61950979f80162e",
    "tools/witness_capture.py": "6e356265172d2a4afe6cfb6c7710b5e49b8d5d3a7a5a945618fecf5b237ad1eb",
    "docs/witness-plan.md": "89f23f1eee21627bdb21f3588e1c61f019e5ffc1fbcec80fd86fbfa75bbd764d"
}


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq105-"+site+".html")).read_bytes()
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
            chunk = re.split(r"</p>" if site == "rail" else r"</div>|</details>|</article>|<h[123]\b|<hr\b", chunk, maxsplit=1)[0]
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
    seen=last.archive(folder)
    pages,_=last.locked()
    for site,batch in pages["panel"].items():
        for (q,_),row in zip(last.restore(site,batch,folder),batch['rows'],strict=True):
            seen.normalized.add(row["normalized"])
            seen.append(q)
    return seen

def screen(site, batch, rows):
    if site == "staffa":
        require(rows[0][1][0] == "Yes.", "Changed repeated passage")
        dropped=batch["rows"].pop(0)
        batch["counts"][dropped["group"]]-=1
        rows=rows[1:]
    return batch,rows


def locked():
    main.pinned(PINS)
    old, _ = last.locked()
    pages = main.validate(json.loads(PANEL.read_bytes()), SITES, set())
    key = json.loads(KEY.read_bytes())
    require(not domains(SITES) & (known_sites() | domains({u: u for u, _ in old["search"]})), "Repeated site")
    for study in (earlier.gap, earlier.single, earlier.coverage, earlier.policy, earlier.chain,
                  earlier.form, earlier.first, earlier.second, last.sufficiency_eval, last.last, last):
        old = json.loads(study.PANEL.read_bytes())
        for fields in (("q",), ("a", "rival", "another")):
            require(not earlier.fingerprints(pages, fields) & earlier.fingerprints(old, fields), "Overlap")
    for s, b in pages["panel"].items():
        rows = key["triples"][s]
        require(len(rows) == len(b["rows"]) and b["counts"]["focus"] >= 2
                and all(re.fullmatch("[DIU]{3}", x) for x in rows), "Bad labels")
        require(all(rows[i-1][j-1] == "D" for i, j in key["indirect"][s]), "Bad indirect evidence")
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
    for site, b in pages["panel"].items():
        if seen is not None:
            current, rows, accepted = choose(extract(site, fetch(site, folder)), seen)
            current, rows = screen(site, current, rows)
            require(accepted and b == current, "Different selection at " + site)
        else:
            rows = restore(site, b, None)
        for i, (q, texts) in enumerate(rows, 1):
            batch[f"{site}.{i}"] = q, texts
    require(len(batch) == 34, "Changed panel")
    return batch


def stations():
    main.pinned(PINS)
    data = capture.prepare()
    hits = json.loads(RESULT.read_bytes())["collect"]
    batch = {}
    for k, q in data["questions"].items():
        if "." not in k:
            continue
        pool = data["pools"][q["station"]][0]
        top = rank(hits[k], pool).meaning[:3]
        batch[k] = q["query"], [pool[j]["text"] for j in top]
    return batch


def score(batch, models):
    from complete_answer import classify, local
    local.identity()
    records = {k: dict(input=digest([q, ts]), proof=[classify(q, t) for t in ts])
               for k, (q, ts) in batch.items()}
    engine = cpu.Cpu(models)
    for k, (q, ts) in batch.items():
        records[k].update(cpu.numbers(q, ts, engine))
    return records
