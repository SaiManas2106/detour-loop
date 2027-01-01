"""Reconstruct and test the withdrawal comparison or recount the recorded decisions without network access."""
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
from tools.replacement_history import archive, choose, domains, known_sites, last
from tools import fare_eval as main
from tools import coverage_eval as base
from replacement_check import withdraw
from collections import Counter
from tools.fact_eval import metrics
from tools import fact_audit as earlier


PANEL = panel.DATA / "replacement-sources.json"
KEY = panel.DATA / "replacement-key.json"
RECORD = panel.DATA / "replacement-scores.json"
SITES = {
    "trail": "https://www.trailblazertransit.com/faq/",
    "coast": "https://coastwideairporttransfers.com.au/faqs/",
    "glas": "https://citysightseeingglasgow.co.uk/answering-your-frequently-asked-questions-faqs-about-our-glasgow-hop-on-hop-off-bus-tour/",
    "dub": "https://dodublin.ie/faqs",
    "hop": "https://www.hop-on-hop-off-bus-tours.com/faq",
    "ams": "https://www.citysightseeingamsterdam.nl/faq",
    "eng": "https://theenglishbus.com/faq",
    "hcoo": "https://www.thehairycoo.com/faqs/"
}
HEADERS = {
    "trail": (r'<a name="question[^"]*">((?:(?!</li>).)*?)</li>\s*</ol>', None),
    "coast": (r'<h4 class="uabb-adv-accordion-button-label"[^>]*>(.*?)</h4>', r'<div class="uabb-adv-accordion-content [^"]*"[^>]*>'),
    "glas": (r'<div class="rs-accordion-question">\s*<h3>(.*?)</h3>', r'<div class="rs-accordion-answer">'),
    "dub": (r'<button class="question">\s*&bull;\s*(.*?)<span class="question-view">', r'<div class="answer"[^>]*>'),
    "hop": (r'<summary>\s*<h3 class="h6 mb-0">(.*?)</h3>', r'<div class="content">'),
    "ams": (r'<span class="accordion__button-text">(.*?)</span>', r'<div class="text-content">'),
    "eng": (r'<span class="c-accordion_heading">(.*?)</span>', r'<div class="c-accordion_content s-content">'),
    "hcoo": (r'<button class="section-content-button"[^>]*>(.*?)</button>', r'<li hidden class="prose section-content[^"]*">'),
}
PINS = {
    "data/sufficiency-scores.json": "6b4f98d664f8fbb6d545255d724925041b06b04820970a5948f872f0c477fe7c",
    "docs/replacement-plan.md": "d85a02efc2c7a4604be82199aacf4a4ac45eaabf46236ffd5e8c9de6f4798d00",
    "replacement_check.py": "d17185ee17d1d2e8fd6124932c735e5476ea1c9f4b2b6a364b98854265c35abf",
    "tests/test_replacement_check.py": "5aca1bda732f48047a2d6fb8c10ca542bc35c64b9fc6babd4f88ba020009e165",
    "tests/test_sufficiency_review.py": "e1e8bd1cdfc89f28e5e4166d8927d5b36d61161d462a57564a0f5340ed6e97c0",
    "tools/replacement_history.py": "dad8c73b57828bc1718d814940208ff86cf9750849eb55fc5c1e6f1fdae164fd",
    "data/replacement-sources.json": "9423995e174c5f749987827263ed9bbac87507af0f9b2e1fcc026061ef7e4f23",
    "data/replacement-key.json": "ac67bd7628c3e934d3a825222af95e798390755cb7fa2007f350ea9e6beb217d",
    "tools/sufficiency_eval.py": "668345e39c0e984e3cffca527312ca34cdf7ead7baf288419a1b81566208da0f"
}
REMOVALS = {"rivals": 0, "other": 1, "pair": 2}


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq103-"+site+".html")).read_bytes()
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
            chunk = re.split(r"</div>|</details>|</article>|<h[123]\b|<hr\b", chunk, maxsplit=1)[0]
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
    for old in (earlier.gap, earlier.single, earlier.coverage, earlier.policy, earlier.chain,
                earlier.form, earlier.first, earlier.second, last):
        known = json.loads(old.PANEL.read_bytes())
        for fields in (("q",), ("a", "rival", "another")):
            require(not earlier.fingerprints(pages, fields) & earlier.fingerprints(known, fields),
                    "Repeated question or passage")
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
            for c, removed in REMOVALS.items():
                decisions = []
                for order in (range(3), reversed(range(3))):
                    keys = base.mapping(order)
                    lines = {k: texts[j] for k, j in keys.items()}
                    stale = next(k for k, j in keys.items() if j == removed)
                    outcomes = withdraw(q, lines, base.select_values(row, keys), stale)
                    decisions.append([[keys.get(d.line), d.status, d.basis] for d in outcomes])
                require(decisions[0] == decisions[1], "Different ID order")
                prior, current, new = decisions[0]
                require(prior == row.get("initial", prior), "Future removal affected initial reading")
                row["initial"] = prior
                row[c] = [current, new]
            records[site].append(row)
        if cpu:
            print(site, "completed", len(batch), flush=True)
    return records


def tally(t, action, original, labels, implied):
    j, status, _ = action
    require((j is None and status in ("ask", "abstain")) or
            (j in labels and status == "inspect"), "Bad decision or removed citation")
    available = "D" in labels.values()
    gap = set(labels.values()) == {"I"}
    valid = labels.get(j) == "D"
    ask = status == "ask"
    t.update(dict(n=1, answerable=available, empty=gap, ask=ask, correct=ask and gap,
                  wrong=ask and available, unsupported=gap and j is not None, quiet=gap and status == "abstain",
                  abstain=status == "abstain", lost=labels.get(original[0]) == "D" and not valid,
                  gained=valid and labels.get(original[0]) != "D",
                  lost_requests=gap and original[1] == "ask" and not ask,
                  indirect=bool(implied), found=j in implied,
                  lost_indirect=original[0] in implied and j not in implied))
    if j is not None:
        t[labels[j]] += 1


def grade(values, pages, key, omit=None):
    require(values.keys() == pages["panel"].keys(), "Bad sites")
    groups = {c: {"prior": Counter(), "single": Counter()} for c in
              ("initial", *REMOVALS, "stress", "all", "cited")}
    for site, batch in values.items():
        if site == omit:
            continue
        for i, (r, triple) in enumerate(zip(batch, key["triples"][site], strict=True), 1):
            indirect = {j-1 for index, j in key["indirect"][site] if index == i}
            init = r["initial"]
            for t in groups["initial"].values():
                tally(t, init, init, dict(enumerate(triple)), indirect)
            for c, removed in REMOVALS.items():
                labels = {j: label for j, label in enumerate(triple) if j != removed}
                original, proposed = r[c]
                names = [c, "all"]
                if c != "other":
                    names.append("stress")
                if init[0] == removed:
                    names.append("cited")
                else:
                    require(original == proposed, "Unexpected change on removal of an uncited line")
                if original != proposed:
                    require(original[0] is not None and proposed[0] is None, "Replaced a citation")
                for name in names:
                    for m, action in zip(("prior", "single"), r[c], strict=True):
                        tally(groups[name][m], action, original, labels, indirect - {removed})
    return groups


def report(records, pages, key):
    totals = grade(records, pages, key)
    for c, methods in totals.items():
        for name, row in methods.items():
            print(c, name, metrics(row), "lost requests", row["lost_requests"])
    gates = base.last.decision(totals)
    gates["all indirect kept"] = not totals["all"]["single"]["lost_indirect"]
    print("Release conditions", gates)
    for site, batch in records.items():
        for i, row in enumerate(batch, 1):
            for c in REMOVALS:
                if row[c][0] != row[c][1]:
                    print("Changed", site, i, c, key["triples"][site][i-1], *row[c])
        print("Without", site, metrics(grade(records, pages, key, omit=site)["stress"]["single"]))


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
                    require(all(a[k] == b[k] for k in (*REMOVALS, "initial")), "Decision drift at "+site)
            print("Rechecked", sum(map(len, inputs.values())), "questions in three withdrawals and both ID orders")
    report(values, pages, key)
    if args.record:
        with RECORD.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{\n"+",\n".join(json.dumps(k)+":[\n"+",\n".join(json.dumps(row, separators=(",", ":"))
                      for row in rows)+"\n]" for k, rows in values.items())+"\n}\n")


if __name__ == "__main__":
    run()
