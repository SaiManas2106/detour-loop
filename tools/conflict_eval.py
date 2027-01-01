"""Reconstruct and test the fact and source comparison or recount the recorded decisions without network access."""
import argparse
import gzip
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.wording_panel import phrases, panel, require
from tools.independent_panel import near, words
from tools.conflict_history import archive, choose, domains, known_sites, last
from tools import fare_eval as main
from tools import coverage_eval as base
from fact_conflict import compare as decide
from tools.fact_eval import report, grade, evidence_counts
from answer_form import evaluate


PANEL = panel.DATA / "conflict-sources.json"
KEY = panel.DATA / "conflict-key.json"
RECORD = panel.DATA / "conflict-scores.json"
SITES = {
    "bank": "https://www.busbank.com/faqs/",
    "orhf": "https://orhf.org/faqs/",
    "hotard": "https://www.hotard.com/faqs/",
    "nz": "https://shuttlesnz.co.nz/faq-frequently-asked-questions/",
    "national": "https://www.nationalbuscharter.com/faq",
    "moreton": "https://www.moretonislandadventures.com.au/frequently-asked-questions/",
    "kem": "https://kemptontrain.com/faqs/",
    "wind": "https://gowindstar.com/about-us/faq"
}
HEADERS = {
    "bank": (r'<span class="bfaq-question-text">(.*?)</span>', r'<div\s+class="bfaq-answer"[^>]*>'),
    "orhf": (r'<h3 class="element element-heading accordion-item-title[^>]*>(.*?)</h3>', r'<div class="accordion-item-body"[^>]*>'),
    "hotard": (r'<span class="aaahinc-aria-accordion__title">(.*?)</span>', r'<div\s+class="aaahinc-aria-accordion__panel"[^>]*>'),
    "nz": (r'(?:<strong>\d+\.\s*</strong>)?<strong>([^<>]+\?)</strong>', None),
    "national": (r'<h3>(.*?)</h3>', None),
    "moreton": (r'<button class="faq-q"><span>(.*?)</span>', r'<div class="faq-a">'),
    "kem": (r'<span class="su-spoiler-icon"></span>([^<>]+)</div>', r'<div class="su-spoiler-content[^>]*>'),
    "wind": (r'<h3 class="elementor-heading-title elementor-size-default">(.*?)</h3>', r'<div class="elementor-element [^>]+elementor-widget-text-editor"[^>]*>'),
}
PINS = {
    "fact_conflict.py": "adb8465f0c98a04e9ee65e7d23c4d407aef74353f107e30c74abd45967351cb8",
    "tests/test_fact_review.py": "7c7f962c3e3fb26c8692758c999dcbf2a085d2866324897fdca88843ebf883f4",
    "tools/conflict_history.py": "f16e5653897ddd9cc8cb5054ef0ef48ed7b94aa19ba792c5132bebc7ed892cb4",
    "docs/conflict-plan.md": "72bf50716b7506edfc3495711de0cd672f6b74b763610688e60623819fed2a7b",
    "data/conflict-key.json": "3954c71836030a9d1114d2a330c1ae07d654bd4ae9f1ae791bf50a3eea544f38",
    "data/conflict-sources.json": "87cf997c1aa4c912e529ce1b5dbecd2441e1eeec782a68a47f76c0e6c13cbcc2",
    "tools/fact_eval.py": "894c4da0e442970bc8c6f85f175ab2911b6ac1ca9dd641612eeb29e672b687fc",
    "data/fact-scores.json": "9387f0dc28fffebbd2fce1ea25d48bb68986d939695531878313cd7cc7c46f19"
}
CONTEXTS = base.CONTEXTS


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq101-"+site+".html")).read_bytes()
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
            chunk = re.split(r"</div>|</details>|</article>|<h2\b", chunk, maxsplit=1)[0]
            yield ix+1, q.replace("\u200b", "").strip(), re.sub(r"^A[:.;]\s+", "", panel.older.plain(chunk).replace("\u200b", "").strip())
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


def locked():
    main.pinned(PINS)
    last.locked()
    pages = main.validate(json.loads(PANEL.read_bytes()), SITES, set())
    key = json.loads(KEY.read_bytes())
    require(len(SITES) == 8, "Study changed")
    require(len(domains(SITES)) == 8 and not known_sites() & domains(SITES), "Repeated website")
    require([u for u, k in pages["search"] if k in SITES] == list(SITES.values()), "Source order changed")
    for site, batch in pages["panel"].items():
        n = len(batch["rows"])
        require(5 <= n <= 10 and batch["counts"]["focus"] >= 2, "Wrong coverage")
        require(n == len(key["triples"][site]), "Bad key")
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
    seen = archive(folder) if folder else None
    batches, used, bags = {}, set(), []
    for site, batch in pages["panel"].items():
        if seen:
            current, rows, accepted = choose(extract(site, fetch(site, folder)), seen)
            require(accepted and current == batch, "Selection changed at "+site)
        else:
            rows = restore(site, batch, None)
        for q, _ in rows:
            require(phrases(q) and not phrases(q) & used and not near(words(q), bags),
                    "Repeated question wording at "+site)
            used.update(phrases(q))
            bags.append(words(q))
        batches[site] = rows
    return batches



def calculate(groups, cpu=None, saved=None):
    records = {}
    for site, batch in groups.items():
        records[site] = []
        for i, (q, texts) in enumerate(batch):
            source = base.numbers(q, texts, cpu) if cpu else saved[site][i]
            row = {f: source[f] for f in base.FIELDS}
            row["proof"] = {}
            for c, ids in CONTEXTS.items():
                reference = base.scenario(q, texts, row, ids)
                decisions = []
                for order in (ids, reversed(ids)):
                    keys = base.mapping(order)
                    lines = {k: texts[j] for k, j in keys.items()}
                    values = base.select_values(row, keys)
                    old = evaluate(q, lines, *values)
                    new, finding = decide(q, lines, values)
                    proof = None
                    if finding is not None:
                        proof = [finding.kind, list(finding.subjects), finding.state, list(finding.span)]
                        if finding.span:
                            left, right = finding.span
                            t = lines[old.line]
                            require(0 <= left < right <= len(t) and t[left:right].strip(), "Bad evidence span")
                    decisions.append(([[keys.get(d.line), d.status, d.basis] for d in (old, new)], proof))
                require(decisions[0] == decisions[1], "Different ID order")
                (old, new), row["proof"][c] = decisions[0]
                row[c] = [old, reference[0], new, *reference[3:]]
            records[site].append(row)
        if cpu:
            print(site, "completed", len(batch), flush=True)
    return records


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--local", type=Path)
    source.add_argument("--online", action="store_true", help="Reconstruct from public FAQ pages")
    parser.add_argument("--models", type=Path, help="Local CPU model folder")
    parser.add_argument("--record", action="store_true", help="Write only if no record exists")
    args = parser.parse_args()
    pages, key = locked()
    require(not args.models or args.local or args.online, "Models need original texts")
    require(not args.record or args.models and args.local and not RECORD.exists(), "Keep the original record")
    values = None if args.record else json.loads(RECORD.read_bytes())
    if args.online or args.local:
        inputs = select(pages, args.local)
        current = calculate(inputs, base.Cpu(args.models) if args.models else None, values)
        if args.record:
            values = current
        else:
            for site, batch in current.items():
                for a, b in zip(batch, values[site], strict=True):
                    require(all(a[k] == b[k] for k in (*CONTEXTS, "proof")), "Decision drift at "+site)
            print("Rechecked", sum(map(len, inputs.values())), "questions in three settings and both ID orders")
    report(values, pages, key)
    if args.record:
        with RECORD.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{\n"+",\n".join(json.dumps(k)+":[\n"+",\n".join(json.dumps(row, separators=(",", ":"))
                      for row in rows)+"\n]" for k, rows in values.items())+"\n}\n")


if __name__ == "__main__":
    run()
