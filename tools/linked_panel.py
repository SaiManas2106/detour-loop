"""Recover the first five qualifying passenger FAQ sources. No approval or publication."""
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
from tools import complete_eval as last, reading_panel as previous
from tools.complete_history import known_sites, domains
from tools.complete_eval import panel, require, choose, main, earlier
from linked_review import LocalScores, expand, requests, canonical

DATA = ROOT / "data"
PANEL = DATA / "linked-sources.json"
KEY = DATA / "linked-key.json"
SITES = {
    "airport": "https://a2bshuttle.com/faq/",
    "bus": "https://busify.com.au/bus-hire-faq-melbourne/",
    "captain": "https://www.captaincook.com.au/info/faq/",
    "car": "https://combinedcars.com/about-us/faq/",
    "coach": "https://colescoaches.com.au/faq/"
}
HEADERS = {
    "airport": (r'<button [^>]+>Q\d+[.]\s*(.*?)</button>', r'<div class="accordion-body [^>]*>'),
    "bus": (r'<h3 class="wp-block-heading">(.*?)</h3>', r'<p>'),
    "captain": (r'<span class="fw-bold"\s*>([^<>]+\?)</span>', r'<div\s+id="collapse-[^>]+>'),
    "car": (r'<a class="elementor-accordion-title"[^>]*>(.*?)</a>', r'<div id="elementor-tab-content-[^>]+>'),
    "coach": (r'<span [^>]*class="[^"]*uael-question-span"[^>]*>(.*?)</span>', r'<div class="uael-accordion-content"[^>]*>'),
}
PINS = {
    "aligned_evidence.py": "5a5df2b67b86e75e108bcba6bb917d579ce9b7bebd29b8b7b93fdccc6cc7836b",
    "linked_review.py": "ff4ffd6b6583537a00209d14edc792baf2b30a0b79f70ec7b40029b681f2134f",
    "docs/linked-plan.md": "14780eeb65ffdcfb00b9f52e54644ae6efdd081c4acaecfc867b67ae69b1c46e",
    "data/linked-key.json": "c3fa54a2d54a512a3e22e3d6efa5a16fc18d076552a6ad7ec1732e07f9f814e1",
    "data/linked-pairs.json": "a76bc0a9c5abeb1eed03ac0994fc629704dccdc6444a5c1300d9264fb3ad8bfd",
    "data/linked-sources.json": "c6bd252c3b229000b3a6d3c006757a4b6643bc8ef6cbf0b2665f643097d6e66b",
    "tools/reading_panel.py": "2a97ebab55dce531318a4762e6585cccc27f04ec3b07ac0b33a3444076f6d2a7",
    "passage_support.py": "a956ad8677bb0e8ec7f2a9d3aebe61e8c9d8107366702dc6e5ead86945cb00c2"
}


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq110-"+site+".html")).read_bytes()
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
    excluded = previous.exclusions()
    data = json.loads(previous.PANEL.read_bytes())
    excluded.update(earlier.fingerprints(data, ("q", "a", "rival", "another")))
    return excluded


screen = previous.screen


def locked():
    main.pinned(PINS)
    old = known_sites()
    for study in (previous, previous.previous, previous.previous.previous, previous.previous.previous.previous, previous.previous.previous.previous.previous, last):
        old |= domains({u: u for u, _ in json.loads(study.PANEL.read_bytes())["search"]})
    require(len(old) == 409 and not domains(SITES) & old, "Repeated website")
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
    require(len(batch) == 48, "Changed panel")
    return batch


PAIRS = DATA / "linked-pairs.json"


def paired(batch):
    result = {}
    for site, rows in json.loads(PAIRS.read_bytes()).items():
        require(len(rows) == 3 and site in SITES, "Unexpected paired site")
        for i, (q, refs, grades, indirect) in enumerate(rows, 1):
            texts = [batch[f"{site}.{v//10}"][1][v%10] for v in refs]
            require(len(requests(q)) == len(grades) == 2 and len(set(texts)) == len(texts) == 3,
                    "Bad split or repeated passage")
            for j, g in enumerate(grades, 1):
                require(re.fullmatch("[DI]{3}", g) and g.count("D") == (i != 3 or j == 1)
                        and (j not in indirect or "D" in g), "Bad part key")
            result[f"{site}.{i}"] = q, texts
    require(len(result) == 15, "Incomplete paired comparison")
    return result


def score(batch, models):
    reader = LocalScores(models)

    def capture(req, texts):
        forms = dict.fromkeys((req.original, canonical(req.original), req.variant))
        return dict(input=digest([req.original, texts]),
                    forms=[dict(query=digest(q), raw=reader(q, texts)) for q in forms])

    public_rows, paired_rows = {}, {}
    pairs = paired(batch)
    for k, (q, ts) in batch.items():
        public_rows[k] = capture(expand(q), ts)
        if len(public_rows) % 10 == 0:
            print("Public", len(public_rows), flush=True)
    for k, (q, ts) in pairs.items():
        paired_rows[k] = [capture(req, ts) for req in requests(q)]
        print("Pair", k, flush=True)
    return dict(public=public_rows, paired=paired_rows)
