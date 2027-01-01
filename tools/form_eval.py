"""Reconstruct and test the answer form comparison or recount the recorded decisions without network access."""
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
from tools.form_history import archive, choose, domains, known_sites, last
from tools import fare_eval as main
from tools import coverage_eval as base
from evidence_chain import recognize
from answer_form import evaluate
from tools.single_eval import metrics


PANEL = panel.DATA / "form-sources.json"
KEY = panel.DATA / "form-key.json"
RECORD = panel.DATA / "form-scores.json"
SITES = {
    "badger": "https://badgerbus.com/route-faq",
    "nom": "https://www.nomago.hr/en/bus-tickets-online/faq",
    "cross": "https://www.thecrossbayferry.com/faqs/",
    "grand": "https://www.grandyorkshire.com/faqs/",
    "starr": "https://www.starrtours.com/frequently-asked-questions/",
    "cruise": "https://cruiseexpress.com.au/heritage-rail-tours-frequently-asked-quesitons/",
    "tan": "https://tanfield-railway.co.uk/faqs/",
    "von": "https://vonlane.com/faq",
    "vt": "https://vttranslines.com/faqs/",
    "miller": "https://ridewithmiller.com/faq/"
}
HEADERS = {
    "badger": (r'<summary[^>]*>(.*?)</summary>', r'<div class="answer">'),
    "nom": (r'<a\b[^>]*aria-controls="collapse[^>]+>(.*?)</a>', r'<div[^>]*itemprop="acceptedAnswer"[^>]*>'),
    "cross": (r'<h4>(.*?)</h4>', r'<div class="vc_toggle_content">'),
    "grand": (r'<button class="section-content-button"[^>]*>(.*?)</button>', r'<li hidden class="prose section-content[^>]*>'),
    "starr": (r'<i class="superior-faq-icon[^>]*></i>([^<>]+)</a>', r'<div class="superior-faq-content[^>]*>'),
    "cruise": (r'<strong>([^<>]+\?)</strong>', None),
    "tan": (r'<button class="section-content-button"[^>]*>(.*?)</button>', r'<li hidden class="prose section-content[^>]*>'),
    "von": (r'<p class="h5">(.*?)</p>', None),
    "miller": (r'<i class="icon-plus-sign"></i>([^<>]+)</a>', r'<div class="inner-toggle-wrap">'),
    "vt": (r'<span class="vc_tta-title-text">(.*?)</span>', r'<div class="vc_tta-panel-body">'),
}
PINS = {
    "answer_form.py": "948eb40a9a877515341d0b1feea7bae081b48a466d2a986c1cd74badc5123a79",
    "tools/form_history.py": "6e20fa1aef18347d76e4c630d2b47d4e956e9c9a44548bcfd6f09f626062dc81",
    "tests/test_answer_form.py": "c879a5682ba6a08dac151fc892c33d41a3b8b36488457be86fc0291699d3dc95",
    "docs/form-plan.md": "f2186993747e5446005fe432816bde71996faaab3462fb22f60daaecdcc3a6b8",
    "data/form-key.json": "bfe0e51f496b068d24f0dc6a72d9b1cd9f3e3b03de7834115df6c06a9544ade5",
    "data/form-sources.json": "94125582c9566dd806c8d9a06a7a07ade1ec1b956790bc4256f023be99376ec8",
    "tools/chain_eval.py": "32bba803cb9ad57ecd5bedeb79e7b5022484421993e2ad7b7ecde889a060e54d",
    "tools/coverage_eval.py": "3238029914161ca50cfcb5e1f278488377834aa60afa40eedc1519be44e2d9e4"
}
CONTEXTS = base.CONTEXTS


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq99-"+site+".html")).read_bytes()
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
    require(len(SITES) == 10, "Study changed")
    require(len(domains(SITES)) == 10 and not known_sites() & domains(SITES), "Repeated website")
    require([u for u, k in pages["search"] if k in SITES] == list(SITES.values()), "Source order changed")
    for site, batch in pages["panel"].items():
        n = len(batch["rows"])
        require(5 <= n <= 10 and batch["counts"]["focus"] >= 2, "Wrong coverage")
        require(n == len(key["triples"][site]), "Bad key")
        for field in ("conditions", "indirect", "equivalent"):
            indices = key[field][site]
            require(len(indices) == len(set(map(str, indices))), "Repeated label")
        require(all(1 <= i <= n for i in key["conditions"][site]), "Bad condition")
        for i, j in key["indirect"][site]+key["equivalent"][site]:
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
            for c, ids in CONTEXTS.items():
                reference = base.scenario(q, texts, row, ids)
                decisions = []
                for order in (ids, reversed(ids)):
                    keys = base.mapping(order)
                    lines = {k: texts[j] for k, j in keys.items()}
                    choices = [fn(q, lines, *base.select_values(row, keys)) for fn in (recognize, evaluate)]
                    decisions.append([[keys.get(d.line), d.status, d.basis] for d in choices])
                require(decisions[0] == decisions[1], "Different ID order")
                old, new = decisions[0]
                row[c] = [old, reference[0], new, *reference[3:]]
            records[site].append(row)
        if cpu:
            print(site, "completed", len(batch), flush=True)
    return records


def grade(values, pages, key, omit=None):
    raw, _ = base.control.grade(values, pages, key, omit)
    return {c: {"prior": r["prior"], "single": r["judge"]} for c, r in raw.items()}


def report(records, pages, key):
    groups = grade(records, pages, key)
    equivalents = grade(records, pages, dict(key, indirect=key["equivalent"]))
    for c, methods in groups.items():
        for name, row in methods.items():
            eq = equivalents[c][name]
            print(c, name, metrics(row), "lost requests", row["lost_requests"],
                  "equivalent", eq["found"], "/", eq["indirect"])
    print("Release conditions", base.last.decision(groups))
    for site, batch in records.items():
        g = grade(records, pages, key, omit=site)
        print("Without", site, metrics(g["stress"]["single"]))
        for i, row in enumerate(batch, 1):
            for c in CONTEXTS:
                if row[c][0] != row[c][2]:
                    print("Changed", site, i, c, key["triples"][site][i-1], row[c][0], row[c][2])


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
                    require(all(a[k] == b[k] for k in CONTEXTS), "Decision drift at "+site)
            print("Rechecked", sum(map(len, inputs.values())), "questions in three settings and both ID orders")
    report(values, pages, key)
    if args.record:
        with RECORD.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{\n"+",\n".join(json.dumps(k)+":[\n"+",\n".join(json.dumps(row, separators=(",", ":"))
                      for row in rows)+"\n]" for k, rows in values.items())+"\n}\n")


if __name__ == "__main__":
    run()
