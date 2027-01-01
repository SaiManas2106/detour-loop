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
from tools import complete_eval as last, selected_panel as previous
from tools.complete_history import known_sites, domains
from tools.complete_eval import panel, require, choose, main, earlier
from tools import coverage_eval as cpu

DATA = ROOT / "data"
PANEL = DATA / "alignment-sources.json"
KEY = DATA / "alignment-key.json"
SITES = {
    "bay": "https://bayexplorer.co.nz/frequently-asked-questions/",
    "cardiff": "https://cardiffcruises.co.uk/help-faqs/",
    "florida": "https://floridabusservice.com/faq/",
    "rocky": "https://rockyrides.com/faq/",
    "bus": "https://bus-service.com/faq",
    "city": "https://www.shuttleparkcity.com/frequently-asked-questions"
}
HEADERS = {
    "bay": (r'<h5 class="et_pb_toggle_title">(.*?)</h5>', r'<div class="et_pb_toggle_content[^>]*>'),
    "breck": (r'<a class="uk-accordion-title"[^>]*>(.*?)</a>', r'<div class="uk-accordion-content">'),
    "cardiff": (r'<a class="elementor-accordion-title"[^>]*>(.*?)</a>', r'<div id="elementor-tab-content-[^>]+>'),
    "florida": (r'<h5 class="toggle-title-tag">(.*?)</h5>', r'<div [^>]*class="toggle-content et-clearfix">'),
    "kiwi": (r'<strong>(\d+[.] [^<>]+)</strong>', None),
    "rocky": (r'<summary>(.*?)</summary>', None),
    "skn": (r'<summary>(.*?)</summary>', r'<div class="skn-faq__a">'),
    "statesman": (r'<div class="accordion-title"><p[^>]*>(.*?)</p>', r'<div class="accordion-content">'),
    "summit": (r'<div class="jet-toggle__label-text">(.*?)</div>', r'<div id="jet-toggle-content-[^>]+>'),
    "telford": (r'<strong>([^<>]+\?)</strong>', None),
    "vintage": (r'<div class="e-n-accordion-item-title-text">(.*?)</div>', r'<div [^>]*role="region"[^>]*>'),
    "waters": (r'<a class="elementor-toggle-title"[^>]*>(.*?)</a>', r'<div id="elementor-tab-content-[^>]+>'),
    "whales": (r'</div>\s*([^<>]+\?)</h4>', r'<div class="toggle-container"[^>]*>'),
    "air": (r'<span style="font-weight:bold;" class="wixui-rich-text__text">([^<>]+\?)</span>', r'<ul class="color_45 wixui-rich-text__text"[^>]*>'),
    "atlantic": (r'<button class="ac-trigger">(.*?)</button>', r'<div class="ac-panel">'),
    "bus": (r'<span class="font-semibold text-\[#0d2035\] text-sm pr-4">(.*?)</span>', r'<div class="faq-answer">'),
    "city": (r'<h3[^>]*>(.*?)</h3>', r'<p class="font_8 [^>]+>'),
}
PINS = {
    "aligned_evidence.py": "5a5df2b67b86e75e108bcba6bb917d579ce9b7bebd29b8b7b93fdccc6cc7836b",
    "tools/fit_alignment.py": "0b333ab24a9b8e7a6b5f5d2a0b2e6a780b8b548c1845e621b025abb6bde0506d",
    "data/alignment-fit.json": "4fd184625cc55d89858e2184e6ae7da384f96585abc9f8ec8a3f2745e88df250",
    "docs/alignment-plan.md": "464014aaef4909764e9cbca6ded9beb6f226e0e0ef9abe3c6da8725ec0a85bdf",
    "data/alignment-key.json": "06c0f78d586980b3c084b9304e93ca7710400d8300ef0188a51afa8d94bf353a",
    "data/alignment-sources.json": "c78af9466f10aff30b264a5e422e9c3fcd979a420108177133b25ce4aac36724",
    "tools/selected_panel.py": "3f43fec006d35dc56e9ac85103b9e0449fcc32d241f74c50a89e069c30a13070",
    "complete_answer.py": "53305c88a2b224936666ff4e9290b57f8893b17c6aa0b8117cc165b52593a573"
}


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq108-"+site+".html")).read_bytes()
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
            chunk = re.split(r"</p>" if site == "kiwi" else r"</div>|</details>|</article>|<h[123]\b|<hr\b", chunk, maxsplit=1)[0]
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
               earlier.form, earlier.first, earlier.second, last.sufficiency_eval, last.last, last, previous.previous.previous, previous.previous, previous)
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
    for study in (previous, previous.previous, previous.previous.previous, last):
        old |= domains({u: u for u, _ in json.loads(study.PANEL.read_bytes())["search"]})
    require(len(old) == 368 and not domains(SITES) & old, "Repeated website")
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
    require(len(batch) == 53, "Changed panel")
    return batch


def score(batch, models):
    from complete_answer import classify, local
    local.identity()
    records = {k: dict(input=digest([q, ts]), proof=[classify(q, t) for t in ts])
               for k, (q, ts) in batch.items()}
    from aligned_evidence import Alignment
    engine = cpu.Cpu(models)
    encoder = Alignment(models)
    for k, (q, ts) in batch.items():
        records[k].update(cpu.numbers(q, ts, engine), alignment=encoder.read(q, ts))
    return records
