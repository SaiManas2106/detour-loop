"""Reconstruct and test the independent complete comparison or recount the recorded decisions without network access."""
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
from tools.complete_history import archive, choose, domains, known_sites, last
from tools import fare_eval as main
from tools import coverage_eval as base
from complete_answer import decide, classify, local, OPTIONS, SYSTEM, LABELS
from tools import sufficiency_eval
from collections import Counter
from tools.fact_eval import grade, metrics
from tools import fact_audit as earlier


PANEL = panel.DATA / "complete-sources.json"
KEY = panel.DATA / "complete-key.json"
RECORD = panel.DATA / "complete-scores.json"
SITES = {
    "mount": "https://mountainrailwv.com/faq/",
    "north": "https://www.diamondnorthexpress.ca/faq",
    "tower": "https://toweroflondonrivertour.com/plan-your-visit/faqs/",
    "two": "https://2tservices.co.uk/uk/faq-uk",
    "cross": "https://www.directferries.com/travel-info/booking-faqs",
    "austin": "https://austinsteamtrain.org/make-reservations/frequently-asked-questions/",
    "trinity": "https://www.trinity-bus.com/faq.html",
    "rapid": "https://www.rapidairporttransfers.co.uk/faq"
}
HEADERS = {
    "mount": (r'<button class="section-content-button"[^>]*>(.*?)</button>', r'<li hidden class="prose section-content[^"]*">'),
    "north": (r'<h3 class="font-syne [^"]*">(.*?)</h3>', r'<div class="text-text-secondary [^"]*">'),
    "tower": (r'<p class="e-n-accordion-item-title-text">(.*?)</p>', r'<div\s+role="region"[^>]*>'),
    "two": (r'<h3>([^<>]+)</h3>', None),
    "cross": (r'<h3>(.*?)</h3>', None),
    "austin": (r'<li>\s*<(?:strong|b)>([^?<>]+\?)', None),
    "trinity": (r'<summary>(.*?)</summary>', None),
    "rapid": (r'<span>([^<>]+\?)\s*</span>\s*<i class="fas fa-chevron-down"', r'<div id="c\d+" class="collapse[^"]*"[^>]*>'),
}
PINS = {
    "complete_answer.py": "53305c88a2b224936666ff4e9290b57f8893b17c6aa0b8117cc165b52593a573",
    "tests/test_complete_answer.py": "f13269c1ba2630e47a165b905804f07116b1fd1a56d4034e0f71bc2f325050c5",
    "tools/complete_history.py": "ba9570ff5997cb950f903bc41c69ef1d2056f0e27d523100f7b862e74cc6b58a",
    "docs/complete-plan.md": "350cd64444d4f682da7bce93a556dfa70623a5737b3a241779da9e2b396c455b",
    "tools/replacement_eval.py": "bc40f7c730cb09c431769450b2b9f1c261a445dc460ae83a548fd6417e2e4619",
    "data/replacement-scores.json": "922f3e7f3e98bec51bb099d480c7c2ca5c95df1b57241edef2d9bab1dc8c0226",
    "data/complete-key.json": "414bc4f6f0cbc84207d77950221dd6eea97da7e90231c7bad4447ae30acefd6d",
    "data/complete-sources.json": "e2bc83d73f1cca48a17c1dc9ed9328e94e086c10626a8d3c202237b260ff514c",
    "local_reader.py": "ffca46e4a53c8447102e2ab5066f36053a0b45063e5df712636658a0d7b49201"
}
CONTEXTS = base.CONTEXTS


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq104-"+site+".html")).read_bytes()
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
            chunk = re.split(r"</li>" if site == "austin" else r"</div>|</details>|</article>|<h[123]\b|<hr\b", chunk, maxsplit=1)[0]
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
                earlier.form, earlier.first, earlier.second, sufficiency_eval, last):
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



def calculate(groups, cpu=None, saved=None, votes=None):
    records = {}
    for site, batch in groups.items():
        records[site] = []
        for i, (q, texts) in enumerate(batch):
            source = base.numbers(q, texts, cpu) if cpu else saved[site][i]
            row = {f: source[f] for f in base.FIELDS}
            row["proof"] = votes[site][i] if votes is not None else saved[site][i]["proof"]
            require(len(row["proof"]) == 3 and set(row["proof"]) <= set(LABELS), "Bad independent checks")
            for c, ids in CONTEXTS.items():
                reference = base.scenario(q, texts, row, ids)
                decisions = []
                for order in (ids, reversed(ids)):
                    keys = base.mapping(order)
                    lines = {k: texts[j] for k, j in keys.items()}
                    labels = {k: row["proof"][j] for k, j in keys.items()}
                    old, new = decide(q, lines, base.select_values(row, keys), labels)
                    decisions.append([[keys.get(d.line), d.status, d.basis] for d in (old, new)])
                require(decisions[0] == decisions[1], "Different ID order")
                old, new = decisions[0]
                row[c] = [old, reference[0], new, *reference[3:]]
            records[site].append(row)
        if cpu:
            print(site, "completed", len(batch), flush=True)
    return records


def readings(groups, progress=None):
    """No answer labels, ranks or model scores. Store each complete batch once for recovery."""
    from hashlib import sha256
    env = local.identity()
    identity = dict(model=env["model"], digest=env["digest"], version=env["version"],
                    options=OPTIONS, prompt=sha256(SYSTEM.encode()).hexdigest())
    votes = {}
    for site, rows in groups.items():
        path = progress / (site+".json") if progress else None
        if path and path.exists():
            cached = json.loads(path.read_bytes())
            require(cached["identity"] == identity and len(cached["results"]) == len(rows), "Changed vote source")
            votes[site] = cached["results"]
        else:
            votes[site] = [[classify(q, t) for t in texts] for q, texts in rows]
            if path:
                with path.open("x", encoding="utf-8") as out:
                    json.dump(dict(identity=identity, results=votes[site]), out)
        print(site, "read", len(rows)*3, "passages", flush=True)
    return votes


def changes(records, key):
    for site, batch in records.items():
        for i, row in enumerate(batch, 1):
            for c in CONTEXTS:
                old, _, new = row[c][:3]
                if old != new:
                    indirect = old[0] is not None and [i, old[0]+1] in key["indirect"][site]
                    yield site, i, c, key["triples"][site][i-1], old, new, indirect


def report(records, pages, key):
    alone = Counter()
    for site, rows in records.items():
        for r, labels in zip(rows, key["triples"][site], strict=True):
            for v, label in zip(r["proof"], labels, strict=True):
                alone["total"] += 1
                alone["valid"] += label == "D"
                if v in ("answer", "indirect"):
                    alone["selected"] += 1
                    alone["correct"] += label == "D"
    print("Independent reader only", dict(alone))
    totals = grade(records, pages, key)
    for c, methods in totals.items():
        for name, row in methods.items():
            print(c, name, metrics(row), "lost requests", row["lost_requests"])
    gates = base.last.decision(totals)
    amended = list(changes(records, key))
    gates["all indirect kept"] = all(not indirect or
        (new[0] is not None and [i, new[0]+1] in key["indirect"][site])
        for site, i, c, labels, old, new, indirect in amended)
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
    parser.add_argument("--progress", type=Path, help="Local scratch directory for the first capture only")
    args = parser.parse_args()
    require(not args.progress or args.record, "Reuse only during initial capture")
    pages, key = locked()
    require(not args.models or args.local or args.online, "Models need original texts")
    require(not args.record or args.models and args.local and not RECORD.exists(), "Keep the original record")
    values = None if args.record else json.loads(RECORD.read_bytes())
    if args.online or args.local:
        inputs = select(pages, args.local)
        if args.progress:
            args.progress.mkdir(exist_ok=True)
        votes = readings(inputs, args.progress) if args.models else None
        current = calculate(inputs, base.Cpu(args.models) if args.models else None, values, votes)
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
