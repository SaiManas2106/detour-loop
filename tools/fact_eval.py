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
from tools.fact_history import archive, choose, domains, known_sites, last
from tools import fare_eval as main
from tools import coverage_eval as base
from fact_evidence import decide
from answer_form import evaluate
from tools.single_eval import metrics


PANEL = panel.DATA / "fact-sources.json"
KEY = panel.DATA / "fact-key.json"
RECORD = panel.DATA / "fact-scores.json"
SITES = {
    "transfer": "https://www.airporttransfers-uk.co.uk/faqs",
    "dung": "https://dungeness-line.com/frequently-asked-questions/",
    "guided": "https://usaguidedtours.com/faq/",
    "heath": "https://www.heathrowgatwickcars.com/frequently-asked-questions/",
    "chi": "https://chicagowatertaxi.com/pages/faq",
    "bat": "https://britainairporttransfers.co.uk/faq/",
    "sara": "https://www.discoversarasotatours.com/faq/",
    "apl": "https://www.airport-pickups-london.com/faq",
    "nap": "https://naplestrolleytours.com/faqs/",
    "eye": "https://www.eyeconairporttransfers.co.uk/faq"
}
HEADERS = {
    "transfer": (r'<a\b[^>]*aria-controls="collapse\d+"[^>]*>(.*?)</a>', r'<div id="collapse\d+"[^>]*>'),
    "dung": (r'<i class="icon-plus-sign"></i>([^<>]+)</a>', r'<div>'),
    "guided": (r'<h2 class="headline-4 accordion-item__title">(.*?)</h2>', r'<div class="accordion-item__body">'),
    "heath": (r'<h3>(.*?)</h3>', None),
    "chi": (r'<span class="accordion__title-text">(.*?)</span>', r'<div class="accordion__text-wrapper"[^>]*>'),
    "bat": (r'<b><span lang="EN-GB">(.*?)</span></b>', None),
    "sara": (r'<button class="section-content-button"[^>]*>(.*?)</button>', r'<li hidden class="prose section-content[^>]*>'),
    "apl": (r'<summary>(.*?)</summary>', r'<div class="answer">'),
    "nap": (r'<h4 class="elementor-heading-title elementor-size-default">(.*?)</h4>', r'<div class="elementor-element [^>]+elementor-widget-text-editor"[^>]*>'),
    "eye": (r'<h2 class="heading-20-medium color-text mb-10 mt-10">(.*?)</h2>', None),
}
PINS = {
    "fact_evidence.py": "97e1287f042348828383bc685de597f3e39702aa5664d04c41306e43caabcf0a",
    "tools/fact_history.py": "05c31b7655ceb807276982eb0f721bf649bc6917ecd3c9e912d8524303dd4e86",
    "tests/test_fact_evidence.py": "f6da29a1afc410efaba4f0f5904bd39869523463a26816991b84af77a5fc4c02",
    "docs/fact-plan.md": "4fab6383885baf4bccd97287a05f037aed6603bb2ef1e5b1ee7b431390798894",
    "data/fact-key.json": "283a4db5a381a9f04a52731e4eb809bbd6d5936ef2f655973fb6425f0d42bc92",
    "data/fact-sources.json": "56a3585a834c415c50a79c1ed7d820a3aba3c1b92d7c4325c306747045d0b0cb",
    "tools/form_eval.py": "55ef4e0a035c3b9dd24542505c03cdc8d876ada2e08cd0006387467d9075edc6",
    "tools/coverage_eval.py": "3238029914161ca50cfcb5e1f278488377834aa60afa40eedc1519be44e2d9e4"
}
CONTEXTS = base.CONTEXTS


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq100-"+site+".html")).read_bytes()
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


def grade(values, pages, key, omit=None):
    raw, _ = base.control.grade(values, pages, key, omit)
    return {c: {"prior": r["prior"], "single": r["judge"]} for c, r in raw.items()}


def evidence_counts(records, key):
    counts = dict(suggested=0, with_offsets=0, passage_sufficient=0)
    for site, batch in records.items():
        for i, row in enumerate(batch):
            for c in ("pair", "rivals"):
                selected = row[c][2][0]
                if selected is not None:
                    counts["suggested"] += 1
                    if row["proof"][c][3]:
                        counts["with_offsets"] += 1
                        counts["passage_sufficient"] += int(key["triples"][site][i][selected] == "D")
    return counts


def report(records, pages, key):
    groups = grade(records, pages, key)

    for c, methods in groups.items():
        for name, row in methods.items():
            print(c, name, metrics(row), "lost requests", row["lost_requests"])
    print("Paired sentence subset", evidence_counts(records, key))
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
                    require(all(a[k] == b[k] for k in (*CONTEXTS, "proof")), "Decision drift at "+site)
            print("Rechecked", sum(map(len, inputs.values())), "questions in three settings and both ID orders")
    report(values, pages, key)
    if args.record:
        with RECORD.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{\n"+",\n".join(json.dumps(k)+":[\n"+",\n".join(json.dumps(row, separators=(",", ":"))
                      for row in rows)+"\n]" for k, rows in values.items())+"\n}\n")


if __name__ == "__main__":
    run()
