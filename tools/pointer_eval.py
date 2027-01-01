"""Reconstruct and test the independent passage suggestion study or recount the recorded decisions without network access."""
import argparse
from collections import Counter
import gzip
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from urllib.parse import urlsplit
from tools.wording_panel import earlier, earlier_sites, reconstruct, phrases, panel, require, sample
from tools import wording_eval as previous
from tools import fare_eval as main
from evidence_pointer import locate
from semantic_review import pair
import math

PANEL = panel.DATA / "pointer-sources.json"
KEY = panel.DATA / "pointer-key.json"
RECORD = panel.DATA / "pointer-scores.json"
SITES = {
    "queens": "https://www.queenslandrailtravel.com.au/PolicyCentre/Pages/AccessibilityFAQ.aspx",
    "toronto": "https://www.harbourtourstoronto.ca/about/faq",
    "vintage": "https://www.vintagerailjourneys.com.au/faqs-about/",
    "cape": "https://www.capewatertours.com/faq/",
    "water": "https://piratewatertaxi.com/faq/",
    "hudson": "https://www.hudsonriverrail.com/faq"
}
HEADERS = {
    "queens": (r'<h3[^>]*>(.*?)</h3>', None),
    "toronto": (r'<h4 class="heading-12">(.*?)</h4>', r'<p class="paragraph-9">'),
    "vintage": (r'<h2 class="uagb-question">(.*?)</h2>', r'<div class="uagb-faq-content">'),
    "cape": (r'<a class="fl-accordion-button-label"[^>]*>(.*?)</a>', r'<div [^>]*class="fl-accordion-content fl-clearfix"[^>]*>'),
    "water": (r'<span class="accordion-title">(.*?)</span>', r'<div class="accordion-content">'),
    "hudson": (r'<h2 style="white-space:pre-wrap;">(.*?)</h2>', None),
}
PINS = {
    "tools/wording_eval.py": "7268e385fa0222ece8c17acbf4b1cf3b1fff31a38f282e6c9dd525fce36556da",
    "evidence_pointer.py": "97e7c0ef231545d52469ff87be19adc2964bdfac5f70de1c5b69412839165b29",
    "answerability.py": "a7bf70ff167e069f5c6bc9bfd941d3abe7e2936123842bbf64d4f543b63bd6ef",
    "docs/pointer-plan.md": "034a2592d09cc2bc6a32dfc36f4bae73a1e470de1af3f8e887bc47cb9f7175b1",
    "semantic_review.py": "8360f5a81734abf7a0e080ac740194b7990c759d8a2e832ffc6932ad573cc039",
    "semantic_models.py": "66b2af2f4a003cdc7fca1988f268f275814c2332159e83262271b00dde443c4a",
    "data/pointer-key.json": "93144ee19a378b84a7575c3f0ba3ef7ed073d15dc9cf3884deded264c0c17f25",
    "data/pointer-sources.json": "030d715dba1a286e9f726ad2740027cee2aa25f7164755142e569e652699388d",
}
CONTEXTS = {"three": (0, 1, 2), "rivals": (1, 2)}


def history(folder):
    pages, _ = previous.locked()
    ids, used, _ = earlier(folder)
    for site, batch in previous.select(pages, folder).items():
        for (q, _), row in zip(batch, pages["panel"][site]["rows"], strict=True):
            ids.add(row["normalized"])
            used.update(phrases(q))
    require(len(ids) == 1954 and len(used) == 7259, "History changed")
    return ids, used


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq92-"+site+".html")).read_bytes()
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
        q = re.sub(r"^\d+[.)]\s+", "", q)
        if "?" not in q:
            continue
        chunk = text[head.end():heads[ix+1].start() if ix+1 < len(heads) else None]
        if content is None:
            if ix+1 == len(heads):
                stop = "</div>" if site == "hudson" else 'href="/accessibletravel"'
                require(stop in chunk, "Missing end of FAQ")
                chunk = chunk.split(stop, 1)[0].split("Back to</span>", 1)[0]
            yield ix+1, q.replace("\u200b", "").strip(), panel.older.plain(chunk).replace("\u200b", "").strip()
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
                yield ix+1, q, re.sub(r"^A:\s+", "", reply)
                break
        require(depth == 0, "Unclosed content at "+site)




def locked():
    main.pinned(PINS)
    previous.locked()
    pages = main.validate(json.loads(PANEL.read_bytes()), SITES, set())
    key = json.loads(KEY.read_bytes())
    require(len(SITES) == 6, "Study changed")
    old = earlier_sites() | {urlsplit(u).hostname.removeprefix("www.") for u in previous.SITES.values()}
    domains = {urlsplit(u).hostname.removeprefix("www.") for u in SITES.values()}
    require(len(domains) == 6 and not old & domains, "Repeated website")
    require([u for u, k in pages["search"] if k in SITES] == list(SITES.values()), "Source order changed")
    for site, batch in pages["panel"].items():
        n = len(batch["rows"])
        require(5 <= n <= 10 and batch["counts"]["focus"] >= 2, "Wrong coverage")
        require(n == len(key["topics"][site]) == len(key["triples"][site]), "Bad key")
        for field in ("conditions", "indirect"):
            indices = key[field][site]
            require(len(indices) == len(set(map(str, indices))), "Repeated label")
        require(all(1 <= i <= n for i in key["conditions"][site]), "Bad condition")
        for i, j in key["indirect"][site]:
            require(1 <= i <= n and 1 <= j <= 3 and key["triples"][site][i-1][j-1] == "D", "Bad evidence")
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


def select(pages, folder):
    batches, used = {}, set()
    if folder:
        ids, used = history(folder)
    for site, batch in pages["panel"].items():
        if folder:
            current, rows, more, _ = sample(extract(site, fetch(site, folder)), ids, used)
            require(current == batch, "Selection changed at "+site)
            ids.update(more)
        else:
            rows = restore(site, batch, None)
        for q, _ in rows:
            require(phrases(q) and not phrases(q) & used, "Repeated question wording at "+site)
            used.update(phrases(q))
        batches[site] = rows
    return batches


def scenario(q, passages, scores, margins, positions):
    """Hide source positions behind opaque IDs. Always test both orders."""
    def run(order):
        keys = {p: chr(97+i) for i, p in enumerate(order)}
        lines = {k: passages[p] for p, k in keys.items()}
        current = {k: scores[p] for p, k in keys.items()}
        spans = {k: margins[p] for p, k in keys.items()}
        hint = locate(q, lines, current, spans)
        found = [p for p in positions if previous.decision(q, lines, keys[p], current)[1]]
        choice = next(p for p in positions if keys[p] == hint.line) if hint else None
        return [found, choice, list(hint.votes) if hint else []]
    result = run(positions)
    require(result == run(reversed(positions)), "Order changed suggestion")
    return result


def calculate(groups, model=None, saved=None, reader=None):
    results = {}
    for site, batch in groups.items():
        results[site] = []
        for i, (q, passages) in enumerate(batch):
            if model is not None:
                scores = model.scores(q, dict(enumerate(passages)))
                margins = [reader(q, text) for text in passages]
            else:
                scores = saved[site][i]["scores"]
                margins = saved[site][i]["margins"]
            row = {name: scenario(q, passages, scores, margins, ids) for name, ids in CONTEXTS.items()}
            row["scores"] = [list(scores[k]) for k in range(3)]
            row["margins"] = margins
            results[site].append(row)
    return results


def grade(values, pages, key, condition=None, omit=None):
    """Count each suggested passage once, including any uncertainty in the denominator."""
    require(values.keys() == pages["panel"].keys(), "Missing records")
    stats = {name: {method: Counter() for method in ("response", "pointer", "union")} for name in CONTEXTS}
    for site, rows in values.items():
        if site == omit:
            continue
        for i, (row, labels) in enumerate(zip(rows, key["triples"][site], strict=True), 1):
            if condition is not None and (i in key["conditions"][site]) != condition:
                continue
            require(len(labels) == len(row["scores"]) == len(row["margins"]) == 3, "Incomplete triple")
            require(set(labels) <= set("DIU") and all(pair(v) for v in row["scores"]), "Invalid records")
            require(all(type(v) in (float, int) and math.isfinite(v) for v in row["margins"]), "Bad margin")
            for name, positions in CONTEXTS.items():
                found, choice, votes = row[name]
                old, hint = set(found), {choice} if choice is not None else set()
                require(old | hint <= set(positions) and len(old) == len(found), "Bad position")
                require((not votes and not hint) or (hint and 2 <= len(set(votes)) == len(votes) <= 3
                        and set(votes) <= {"question", "relevance", "answer span"}), "Bad vote")
                good = {p for p in positions if labels[p] == "D"}
                indirect = {p for p in positions if [i, p+1] in key["indirect"][site]}
                none = all(labels[p] == "I" for p in positions)
                for method, picks in (("response", old), ("pointer", hint), ("union", old | hint)):
                    tally = stats[name][method]
                    tally.update(labels[p] for p in picks)
                    tally.update(questions=1, offered=int(bool(picks)), answerable=int(bool(good)),
                                 covered=int(bool(picks & good)), overlap=len(hint & old),
                                 indirect=len(indirect), identified=len(picks & indirect),
                                 neither=int(none), unsupported=int(none and bool(picks)))
    return stats


def report(values, pages, key):
    for group, flag in (("All", None), ("Conditional", True), ("Other", False)):
        for name, methods in grade(values, pages, key, flag).items():
            for method, r in methods.items():
                n = r["D"] + r["I"] + r["U"]
                precision = f'{r["D"]/n:.1%}' if n else "n/a"
                print(group, name, method, precision, "95% met" if n and 100*r["D"] >= 95*n else "below or undefined",
                      dict(r))
    for site in SITES:
        r = grade(values, pages, key, omit=site)["three"]["pointer"]
        print("Without", site, "sufficient", r["D"], "insufficient", r["I"], "uncertain", r["U"])


def run():
    from semantic_review import Verifier
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--local", type=Path)
    source.add_argument("--online", action="store_true", help="Reconstruct from public FAQ pages")
    parser.add_argument("--models", type=Path, help="Local CPU model folder")
    parser.add_argument("--record", action="store_true", help="Write only if no record exists")
    parser.add_argument("--rebuild-history", type=Path, help="Reconstruct prior wording files from historical archives")
    args = parser.parse_args()
    if args.rebuild_history:
        reconstruct(args.rebuild_history)
        return
    pages, key = locked()
    require(not args.models or args.local or args.online, "Models need original texts")
    require(not args.record or args.models and args.local and not RECORD.exists(), "Keep the original record")
    values = None if args.record else json.loads(RECORD.read_bytes())
    if args.online or args.local:
        inputs = select(pages, args.local)
        model = Verifier.open(args.models) if args.models else None
        from answerability import Reader
        current = calculate(inputs, model, values, Reader(args.models) if model else None)
        if args.record:
            values = current
        else:
            for site, batch in current.items():
                for a, b in zip(batch, values[site], strict=True):
                    require(all(a[k] == b[k] for k in CONTEXTS), "Decision drift at "+site)
            print("Rechecked", sum(map(len, inputs.values())), "questions in two settings and both ID orders")
    report(values, pages, key)
    if args.record:
        with RECORD.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{\n"+",\n".join(json.dumps(k)+":[\n"+",\n".join(json.dumps(row, separators=(",", ":"))
                      for row in rows)+"\n]" for k, rows in values.items())+"\n}\n")


if __name__ == "__main__":
    run()
