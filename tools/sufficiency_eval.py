"""Reconstruct and test the independent sufficiency comparison or recount the recorded decisions without network access."""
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
from tools.sufficiency_history import archive, choose, domains, known_sites, last
from tools import fare_eval as main
from tools import coverage_eval as base
from sufficiency import compare
from tools.fact_eval import grade, metrics
from tools import fact_audit as earlier


PANEL = panel.DATA / "sufficiency-sources.json"
KEY = panel.DATA / "sufficiency-key.json"
RECORD = panel.DATA / "sufficiency-scores.json"
SITES = {
    "dfds": "https://www.dfds.com/en-gb/passenger-ferries/customer-service/faqs",
    "harb": "https://theharbourferry.co.uk/faqs/",
    "fly": "https://www.flyparking.be/en/faq",
    "nb": "https://parknboston.com/faq/",
    "se": "https://www.southeasternrailway.co.uk/help/support/faqs/planning-your-journey/accessible-travel",
    "quick": "https://quickcoach.com/en/faq",
    "musk": "https://muskokacruises.com/pages/faqs",
    "sav": "https://savannahharborcruises.com/faqs/",
    "queen": "https://junglequeen.com/frequently-asked-questions/",
    "treas": "https://treasurecoastrivercruises.com/contact-faq/"
}
HEADERS = {
    "dfds": (r'<h4\b[^>]*>(.*?)</h4>', None),
    "harb": (r'<h4 class="font-heading[^"]*">(.*?)</h4>', r'<div class="wysiwyg(?: pl-6)?">'),
    "fly": (r'<summary>(.*?)</summary>', r'<div class="faq-item__a rich">'),
    "nb": (r'<div class="accordion-title">(.*?)</div>', r'<div class="accordion-inner">'),
    "se": (r'<span class="c-accordion-item__title [^"]*">(.*?)</span>', r'<div class="c-accordion-item__body [^"]*"[^>]*>'),
    "quick": (r'<summary>(.*?)</summary>', None),
    "musk": (r'<span class="type__body--bold text-left">(.*?)</span>', r'<div\s+class="accordion-content [^"]*"[^>]*>'),
    "sav": (r'<summary>(.*?)</summary>', r'<div class="shc-faq-answer">'),
    "queen": (r'<p>\s*<strong>([^<>]+\?)\s*</strong>', None),
    "treas": (r'<h3 class="fl-accordion-button-label"[^>]*>(.*?)</h3>', r'<div[^>]*class="fl-accordion-content[^"]*"[^>]*>'),
}
PINS = {
    "sufficiency.py": "668f5bb094a9fddcfffafb3fc48a9cb3f76b3cdc15236ef88e7ad36b73df00d5",
    "tools/fit_sufficiency.py": "c64d3ed56ac61798f86a5f233c33280e86dca1016f8e0975db5ba7b123fcaaed",
    "tools/sufficiency_history.py": "3db74cf8fabb12decce157400894c3e5fd8f84b0ee179176bbee2320ec03d886",
    "data/sufficiency-fit.json": "0e14cd4e070a0d43bfda1873f9f9dec21629759c042f26f021b409c20760a67a",
    "docs/sufficiency-plan.md": "1d05447d11730d29410c643f14e5b8eb546cb089dc37bb224d3eba233b53d510",
    "tests/test_sufficiency.py": "89c9d9824d9f32374c1de1df76f5b2e53b41562cadcc5525714aab6478f713d6",
    "data/sufficiency-sources.json": "6b41263beeb4934564e55063c151075118cf408e5abef8ff2314b4b0635059d8",
    "data/sufficiency-key.json": "e97e5b9836260374b2919c1ed262bc5852e5a1fb0783d4f29a75d29698e21d02",
    "tools/conflict_eval.py": "8d60fb725df03934bf2a6054f37be98752c3414d81434c6d4eae0b0880c8b653",
    "tools/fact_audit.py": "035966ed0d0e5ca657b2960d708c9686a613a10e123f19bcd3197cf8d9a35874",
    "data/conflict-scores.json": "c68eff363bab58c1a7177c5caaf359f54600cbba4ce3378cbe7c27079b4aacd5"
}
CONTEXTS = base.CONTEXTS


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq102-"+site+".html")).read_bytes()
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
            chunk = re.split(r"</div>|</details>|</article>|<h[123]\b|</accordionitem>|<hr\b" if site != "quick" else r"</details>|</div>", chunk, maxsplit=1)[0]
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
    require(len(SITES) == 10, "Study changed")
    require(len(domains(SITES)) == 10 and not known_sites() & domains(SITES), "Repeated website")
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
                earlier.form, earlier.first, earlier.second):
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
            proof = [None] * len(texts)
            for c, ids in CONTEXTS.items():
                reference = base.scenario(q, texts, row, ids)
                decisions = []
                for order in (ids, reversed(ids)):
                    keys = base.mapping(order)
                    lines = {k: texts[j] for k, j in keys.items()}
                    old, new, evidence = compare(q, lines, base.select_values(row, keys))
                    for k, v in evidence.items():
                        j = keys[k]
                        record = [round(v.margin, 6), v.detail_unverified, v.weak]
                        require(proof[j] in (None, record), "Context changed the evidence")
                        proof[j] = record
                    decisions.append([[keys.get(d.line), d.status, d.basis] for d in (old, new)])
                require(decisions[0] == decisions[1], "Different ID order")
                old, new = decisions[0]
                row[c] = [old, reference[0], new, *reference[3:]]
            row["proof"] = proof
            records[site].append(row)
        if cpu:
            print(site, "completed", len(batch), flush=True)
    return records


def changes(records, key):
    for site, batch in records.items():
        for i, row in enumerate(batch, 1):
            for c in CONTEXTS:
                old, _, new = row[c][:3]
                if old != new:
                    indirect = old[0] is not None and [i, old[0]+1] in key["indirect"][site]
                    yield site, i, c, key["triples"][site][i-1], old, new, indirect


def report(records, pages, key):
    totals = grade(records, pages, key)
    for c, methods in totals.items():
        for name, row in methods.items():
            print(c, name, metrics(row), "lost requests", row["lost_requests"])
    gates = base.last.decision(totals)
    amended = list(changes(records, key))
    gates["all indirect kept"] = not any(item[-1] for item in amended)
    print("Release conditions", gates)
    for item in amended:
        print("Changed", *item)
    for site in records:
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
                    require(all(a[k] == b[k] for k in (*CONTEXTS, "proof")), "Decision drift at "+site)
            print("Rechecked", sum(map(len, inputs.values())), "questions in three settings and both ID orders")
    report(values, pages, key)
    if args.record:
        with RECORD.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{\n"+",\n".join(json.dumps(k)+":[\n"+",\n".join(json.dumps(row, separators=(",", ":"))
                      for row in rows)+"\n]" for k, rows in values.items())+"\n}\n")


if __name__ == "__main__":
    run()
