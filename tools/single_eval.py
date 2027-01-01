"""Reconstruct and test the single passage comparison or recount the recorded decisions without network access."""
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
from tools.wording_panel import phrases, panel, require
from tools.single_history import archive, choose, domains, known_sites, near, words
from tools import gap_eval as previous
from tools import fare_eval as main
from answer_gap import assess, compact
from single_passage import inspect, verify


PANEL = panel.DATA / "single-sources.json"
KEY = panel.DATA / "single-key.json"
RECORD = panel.DATA / "single-scores.json"
SITES = {
    "syd": "https://watertaxisydney.com.au/faq/",
    "vip": "https://vipwatertaxis.com.au/faqs/",
    "groome": "https://groometransportation.com/minneapolis-st-paul-airport/st-cloud-faq/",
    "ohio": "https://www.ohiorailexperience.com/faq",
    "grass": "https://www.bluegrassrailroad.com/faqs",
    "smoky": "https://gsmr.com/faq/",
    "scenic": "https://sceniccitytours.com/faq/",
    "maine": "https://www11.maine.gov/dot/index.php/programs-services/ferry/frequently-asked-questions",
    "wis": "https://wisferry.com/faq/",
    "block": "https://www.blockislandferry.com/faqs/",
    "flix": "https://www.flixbus.co.uk/tips-and-faqs",
    "epic": "https://www.epicmountainexpress.com/faqs"
}
HEADERS = {
    "syd": (r'<h2>(.*?)</h2>', None),
    "vip": (r'<summary>(.*?)</summary>', None),
    "groome": (r'<(?:strong|b)>(?:\s*<br />)?\s*([^<>]+\?)\s*(?:<br />\s*)?</(?:strong|b)>', None),
    "ohio": (r'<h3 style="white-space:pre-wrap;">(.*?)</h3>', None),
    "grass": (r'<p class="font_8 wixui-rich-text__text" style="font-size:18px;">(.*?)</p>', None),
    "smoky": (r'<span class="ha-toggle__item-title-text">(.*?)</span>', r'<div id="ha-toggle__item-content-[^>]*>'),
    "scenic": (r'<button class="section-content-button"[^>]*>(.*?)</button>', r'<li hidden class="prose section-content[^>]*>'),
    "maine": (r'<dt>(.*?)</dt>', r'<dd>'),
    "wis": (r'<summary [^>]*>(.*?)</summary>', None),
    "block": (r'<summary>(.*?)</summary>', r'<div>'),
    "flix": (r'<summary class="flix-accordion__title"[^>]*>(.*?)</summary>', r'<article class="flix-accordion__content[^>]*>'),
    "epic": (r'<a [^>]*href="#collapse[^>]*>(.*?)</a>', r'<div id="collapse[^>]*>'),
}
PINS = {
    "data/single-key.json": "6cf5c93b0e721ae9a389243e5692856d060230bf3446496751a9b1b7a9d0570b",
    "data/single-sources.json": "39e33d4d865e81711847ae5a47cd177f1f80f5f51fcaf561dd022eeda6bacb3c",
    "docs/single-plan.md": "09eb6e644a81d04dacee10cdd455f1799e7690c0b6a650bb1513640990a637fa",
    "tools/single_history.py": "ccfe328130c80498e17a48074ed8c461cd7c3c0c1a53c08206ef31a3284bc24b",
    "single_passage.py": "a2e7e2e42c33f30d3beb422992816271fb275d37f05ed12cdc632af9d414f65e",
    "tools/gap_eval.py": "50dd57ae903633741226a1b5a465a22041fa869d6f9f455695dc05fe6c162232",
    "tools/fit_single.py": "cc99e53f8707c04652f0856ef7735b48b8b619fb87c0f76bd47099d51e62addf",
    "data/single-fit.json": "8035949c5a554c10de7890f4b0fc6509f7f59e7fac608f5b1597b6c9e1a8dad2"
}
CONTEXTS = previous.CONTEXTS

def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq95-"+site+".html")).read_bytes()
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
                require("</div>" in chunk or "</details>" in chunk, "Missing end of FAQ")
            chunk = re.split(r"</div>|</details>|<h2\b", chunk, maxsplit=1)[0]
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
                yield ix+1, q, re.sub(r"^A[:.]\s+", "", reply)
                break
        require(depth == 0, "Unclosed content at "+site)


def locked():
    main.pinned(PINS)
    previous.locked()
    pages = main.validate(json.loads(PANEL.read_bytes()), SITES, set())
    key = json.loads(KEY.read_bytes())
    require(len(SITES) == 12, "Study changed")
    require(len(domains(SITES)) == 12 and not known_sites() & domains(SITES), "Repeated website")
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


def scenario(q, passages, scores, margins, checks, positions):
    """Use only the presented texts and their fixed CPU scores. Reverse IDs and order."""
    def run(order):
        keys = {p: chr(97+i) for i, p in enumerate(order)}
        lines, current, spans, direct = ({k: src[p] for p, k in keys.items()}
                                         for src in (passages, scores, margins, checks))
        plain = compact(q, lines, current, spans)
        old = assess(q, lines, current, spans, direct)
        new, evidence = inspect(q, lines, current, spans, direct)
        for k, row in evidence.items():
            alone = verify(q, lines[k], current[k], spans[k], direct[k])
            require(row == alone, "Evidence changed with another passage")
        reverse = {v: k for k, v in keys.items()}
        result = [[reverse.get(d.line), d.status, d.basis] for d in (plain, old, new)]
        if positions == CONTEXTS["pair"]:
            from tools.review_question import intent_view
            result.append([intent_view(q, lines, [keys[p]], current, coverage=True)[0].paired for p in positions])
        return result

    result = run(positions)
    require(result == run(reversed(positions)), "Order changed suggestion")
    return result


def calculate(groups, model=None, saved=None, reader=None, judge=None):
    results = {}
    for site, batch in groups.items():
        results[site] = []
        for i, (q, passages) in enumerate(batch):
            if model is not None:
                scores = model.scores(q, dict(enumerate(passages)))
                margins = [reader(q, text) for text in passages]
                checks = [judge(q, text) for text in passages]
            else:
                r = saved[site][i]
                scores, margins, checks = r["scores"], r["margins"], r["checks"]
            row = {name: scenario(q, passages, scores, margins, checks, ids) for name, ids in CONTEXTS.items()}
            row.update(scores=[list(scores[k]) for k in range(3)], margins=margins, checks=checks)
            row["alone"] = [verify(q, text, scores[j], margins[j], checks[j]).status
                            for j, text in enumerate(passages)]
            results[site].append(row)
        if model is not None:
            print(site, "completed", len(batch), flush=True)
    return results



def alone(values, key):
    counts = Counter()
    for site, batch in values.items():
        for row, labels in zip(batch, key["triples"][site], strict=True):
            for status, label in zip(row["alone"], labels, strict=True):
                require(status in ("weak", "corroborated", "unresolved"), "Unknown evidence label")
                counts[status, label] += 1
    return counts


def grade(values, pages, key, omit=None, conditional=None):
    """Reuse the previous denominators with the compact reader in the reference slot."""
    raw, warnings = previous.grade(values, pages, key, omit, conditional)
    return {c: {"prior": r["prior"], "four": r["compact"], "single": r["judge"]}
            for c, r in raw.items()}, warnings


ratio, metrics, meets = previous.ratio, previous.metrics, previous.meets


def decision(groups):
    old, full = (groups["rivals"][k] for k in ("prior", "single"))
    stress = groups["stress"]["single"]
    return {
        "fewer unsupported": full["unsupported"] < old["unsupported"],
        "all successes kept": all(not (v["single"]["lost"] or v["single"]["lost_requests"])
                                  for v in groups.values()),
        "suggestion precision": meets(stress["D"], stress["D"]+stress["I"]+stress["U"]),
        "request precision": meets(stress["correct"], stress["ask"]),
    }


def report(values, pages, key):
    groups, warnings = grade(values, pages, key)
    for c, methods in groups.items():
        for name, t in methods.items():
            print(c, name, metrics(t))
    print("Earlier editor P", ratio(warnings["I"], warnings["I"]+warnings["D"]),
          "R", ratio(warnings["I"], warnings["n"]))
    print("Release conditions", decision(groups))
    print("Independent passages", dict(alone(values, key)))
    conditions = grade(values, pages, key, conditional=True)[0]["stress"]
    for name in conditions:
        print("Conditional", name, metrics(conditions[name]))
    for site in SITES:
        g, _ = grade(values, pages, key, omit=site)
        print("Stress without", site, metrics(g["stress"]["single"]))


def run():
    from semantic_review import Verifier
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
        model = Verifier.open(args.models) if args.models else None
        from answerability import Reader
        from passage_judge import Judge
        current = calculate(inputs, model, values, Reader(args.models) if model else None,
                            Judge(args.models) if model else None)
        if args.record:
            values = current
        else:
            for site, batch in current.items():
                for a, b in zip(batch, values[site], strict=True):
                    require(all(a[k] == b[k] for k in (*CONTEXTS, "alone")), "Decision drift at "+site)
            print("Rechecked", sum(map(len, inputs.values())), "questions in three settings and both ID orders")
    report(values, pages, key)
    if args.record:
        with RECORD.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{\n"+",\n".join(json.dumps(k)+":[\n"+",\n".join(json.dumps(row, separators=(",", ":"))
                      for row in rows)+"\n]" for k, rows in values.items())+"\n}\n")


if __name__ == "__main__":
    run()
