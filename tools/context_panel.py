"""Recover the first six qualifying passenger FAQ sources. No approval or publication."""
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
from tools import complete_eval as last, witness_panel as previous
from tools.complete_history import known_sites, domains
from tools.complete_eval import panel, require, choose, main, earlier
from tools import coverage_eval as cpu

DATA = ROOT / "data"
PANEL = DATA / "context-sources.json"
KEY = DATA / "context-key.json"
SITES = {
    "french": "https://frenchlicktrain.com/about/faqs/",
    "south": "https://southernshuttle.co.za/frequently-asked-questions/",
    "wanaka": "https://www.wanakatransfers.co.nz/faq.php",
    "red": "https://www.redfunnel.co.uk/faqs",
    "watch": "https://alaskawhalewatch.net/faq/",
    "golden": "https://gobusgoldenbay.co.nz/faq/"
}
HEADERS = {
    "french": (r'<a class="elementor-toggle-title"[^>]*>(.*?)</a>', r'<div id="elementor-tab-content-[^>]+>'),
    "south": (r'<h3 class="et_pb_toggle_title">(.*?)</h3>', r'<div class="et_pb_toggle_content[^>]*>'),
    "sea": (r'<h5 class="et_pb_toggle_title">(.*?)</h5>', r'<div class="et_pb_toggle_content[^>]*>'),
    "sky": (r'<button class="section-content-button"[^>]*>(.*?)</button>', r'<li hidden class="prose section-content[^"]*">'),
    "wanaka": (r'<p><strong>(\d+\. [^<>]+?)</strong></p>', r'<p>'),
    "red": (r'<button id="faq-[^"]+"><h5>\s*<span>(.*?)</span>', r'<div class="answer">'),
    "watch": (r'<h5 class="et_pb_toggle_title">(.*?)</h5>', r'<div class="et_pb_toggle_content[^>]*>'),
    "golden": (r'<span>([^<>]+\?)</span>\s*</button>', r'<div id="faq-[^>]+>'),
    "bok": (r'<summary>(.*?)</summary>', r'<div class="bb-faq-a">'),
    "valley": (r'<button class="section-content-button"[^>]*>(.*?)</button>', r'<li hidden class="prose section-content[^"]*">'),
    "blue": (r'<h5>(.*?)</h5>', r'<div class="answer-text[^"]*">'),
    "harv": (r'<button class="section-content-button"[^>]*>(.*?)</button>', r'<li hidden class="prose section-content[^"]*">')
}
PINS = {
    "context_guard.py": "926b5be85652a1911244d54b3b361928177ca9bd9aa7a665e2f65e547756e858",
    "tests/test_context_guard.py": "272a6b0011e4b52747c0366b509fb508c956e575bd9af09c0928aeae61e742c2",
    "docs/context-plan.md": "7122175777e37d8b3e5aedae4433e24d38916eaaf2372e9efec9bb6456903ecf",
    "data/context-key.json": "43547aa0f82e4a5021ccf0d7d0f8ee7c892fdaa6bab2071acc9872c0634b7014",
    "data/context-sources.json": "4a57c5361d47b9dcc354e5efa6d40cbc77724bcc399d3082bbded9188ea041a7",
    "tools/witness_panel.py": "21be10dc33c5a261ab477b4fd6c0525ce81550dd8cf66870474f1543b4e1b957"
}


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq106-"+site+".html")).read_bytes()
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
    seen = previous.history(folder)
    pages, _ = previous.locked()
    for site, batch in pages["panel"].items():
        for (q, _), row in zip(previous.restore(site, batch, folder), batch["rows"], strict=True):
            seen.normalized.add(row["normalized"])
            seen.append(q)
    return seen


def exclusions():
    studies = (earlier.gap, earlier.single, earlier.coverage, earlier.policy, earlier.chain,
               earlier.form, earlier.first, earlier.second, last.sufficiency_eval, last.last, last, previous)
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
    for study in (previous, last):
        old |= domains({u: u for u, _ in json.loads(study.PANEL.read_bytes())["search"]})
    require(len(old) == 341 and not domains(SITES) & old, "Repeated website")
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
    require(len(batch) == 56, "Changed panel")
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
