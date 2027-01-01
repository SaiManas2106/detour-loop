"""Reconstruct and test the missing-answer comparison or recount the recorded decisions without network access."""
import argparse
from collections import Counter
import gzip
from io import BytesIO
import json
import math
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.wording_panel import phrases, panel, require
from tools.independent_panel import archive, choose, domains, known_sites, near, words
from tools import absence_eval as previous
from tools import fare_eval as main
from answer_gap import assess, compact
from semantic_review import pair
from passage_support import compare


PANEL = panel.DATA / "gap-sources.json"
KEY = panel.DATA / "gap-key.json"
RECORD = panel.DATA / "gap-scores.json"
SITES = {
    "blue": "https://brscenic.com/faqs/",
    "royal": "https://royalgorgeroute.com/about/faq/",
    "fork": "https://bsfsry.com/faq/",
    "loop": "https://www.georgetownlooprr.com/faqs-directions/",
    "city": "https://city-sightseeing.com/en/frequently-asked-questions",
    "kintyre": "https://kintyreexpress.com/faqs/",
    "redcar": "https://redcarservice.com/FAQs/",
    "super": "https://www.supershuttle.com/faq/",
    "yosemite": "https://ymsprr.com/faq/",
    "pacific": "https://psrm.org/frequently-asked-questions/",
    "surf": "https://news.pacificsurfliner.com/faqs",
    "verde": "https://verdecanyonrr.com/plan-your-visit/faqs/"
}
HEADERS = {
    "blue": (r'<a class="elementor-toggle-title"[^>]*>(.*?)</a>', r'<div id="elementor-tab-content-[^>]*>'),
    "royal": (r'<a [^>]*class="nectar-inherit-h5 toggle-heading"[^>]*>(.*?)</a>', r'<div id="toggle-panel-[^>]*>'),
    "fork": (r'<a class="elementor-accordion-title"[^>]*>(.*?)</a>', r'<div id="elementor-tab-content-[^>]*>'),
    "loop": (r'<span class="accordion__question">(.*?)</span>', r'<div class="accordion__content[^>]*>'),
    "city": (r'<div class="faq-item__question-title"[^>]*>(.*?)</div>', r'<div class="faq-item__answer"[^>]*>'),
    "kintyre": (r'<h5 class="tm_pb_toggle_title">\s*Q\.\s*(.*?)</h5>', r'<div class="tm_pb_toggle_content[^>]*>'),
    "redcar": (r'<h3 id="q\d+">(.*?)</h3>', None),
    "super": (r'<h3 class="toggle-trigger"[^>]*>(.*?)</h3>', r'<div class="toggle-area-content"[^>]*>'),
    "yosemite": (r'<button class="section-content-button"[^>]*>(.*?)</button>', r'<li hidden class="prose section-content[^>]*>'),
    "pacific": (r'<span class="accordion-title-wrap">(.*?)</span>', r'<div id="acc-[^>]*>'),
    "surf": (r'<div class="item_name">(.*?)</div>', None),
    "verde": (r'<h4 class="eael-accordion-tab-title">(.*?)</h4>', r'<div id="elementor-tab-content-[^>]*>'),
}
PINS = {
    "data/gap-key.json": "0eddb6890f900dbad19ea7aeb3690784b3d925debd12ed5c55361b1199aefdee",
    "data/gap-sources.json": "5591061f5ecfb43d2ec3e0201d91b8ab4a8261039b30549639312fc8c5c12fc1",
    "docs/answer-gap-plan.md": "794eb29735bd28072aded73e658ac5cf2b2cbe75042414ccc3c9788f742b3b0c",
    "tools/independent_panel.py": "a20789149dd3bb033012d445ade19aaded003817f9f5a9ee70c58597633828ed",
    "passage_judge.py": "d65c30dd10ce76b7a85d3fce92a27825f7e14315e11d23da766c69ba1bf03c4c",
    "answer_gap.py": "451406a28729ef3df09c7911a0549f40f6b03e32f799bd9daaa45f3cbdc608c3",
    "tools/absence_eval.py": "186aaa8a67e5c711ebdfac8c929e980dc65c408edf3c2da46011a578aa26a91e"
}
CONTEXTS = {"three": (0, 1, 2), "pair": (0, 1), "rivals": (1, 2)}

def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq94-"+site+".html")).read_bytes()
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
                require("</div>" in chunk, "Missing end of FAQ")
            chunk = re.split(r"</div>|<h2\b", chunk, maxsplit=1)[0]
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
        old = compare(q, lines, current, spans)
        plain = compact(q, lines, current, spans)
        new = assess(q, lines, current, spans, direct)
        reverse = {v: k for k, v in keys.items()}
        result = [[reverse.get(d.line), d.status, d.basis] for d in (old, plain, new)]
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
            results[site].append(row)
        if model is not None:
            print(site, "completed", len(batch), flush=True)
    return results


def grade(values, pages, key, omit=None, conditional=None):
    """Treat uncertainty as a failure for both precision targets. Never credit silence."""
    require(values.keys() == pages["panel"].keys(), "Bad sites")
    names = ("prior", "compact", "judge")
    groups = {c: {m: Counter() for m in names} for c in (*CONTEXTS, "stress")}
    warnings = Counter()
    for site, batch in values.items():
        if site == omit:
            continue
        for i, (row, labels) in enumerate(zip(batch, key["triples"][site], strict=True), 1):
            if conditional is not None and (i in key["conditions"][site]) != conditional:
                continue
            require(len(labels) == len(row["scores"]) == len(row["margins"]) == len(row["checks"]) == 3
                    and set(labels) <= set("DIU"), "Wrong record shape")
            require(all(pair(s) for s in row["scores"]) and
                    all(math.isfinite(v) for v in row["margins"]+row["checks"]), "Bad input scores")
            for c, positions in CONTEXTS.items():
                old, prior, _ = row[c][0]
                sufficient = {j for j in positions if labels[j] == "D"}
                empty = all(labels[j] == "I" for j in positions)
                implied = {j for j in positions if [i, j+1] in key["indirect"][site]}
                for method, (choice, status, reason) in zip(names, row[c][:3], strict=True):
                    require(choice in (*positions, None) and status in ("inspect", "abstain", "ask")
                            and (choice is not None) == (status == "inspect") and reason, "Bad decision")
                    ask, abstain = status == "ask", status == "abstain"
                    tally = Counter(n=1, answerable=int(bool(sufficient)), empty=int(empty),
                                    lost=int(old in sufficient and choice not in sufficient),
                                    gained=int(old not in sufficient and choice in sufficient),
                                    lost_requests=int(empty and prior == "ask" and not ask),
                                    gained_requests=int(empty and prior != "ask" and ask),
                                    ask=int(ask), correct=int(ask and empty), wrong=int(ask and bool(sufficient)),
                                    unsupported=int(empty and choice is not None), abstain=int(abstain),
                                    quiet=int(empty and abstain), indirect=int(bool(implied)), found=int(choice in implied))
                    if choice is not None:
                        tally[labels[choice]] += 1
                    groups[c][method].update(tally)
                    if c != "three":
                        groups["stress"][method].update(tally)
            flags = row["pair"][3]
            require(len(flags) == 2 and all(type(f) is bool for f in flags), "Bad warning record")
            if set(labels[:2]) == {"D", "I"}:
                warnings["n"] += 1
                for flag, label in zip(flags, labels):
                    warnings[label] += int(flag)
    return groups, warnings


def ratio(a, b):
    return f"{a}/{b} ({a/b:.1%})" if b else "n/a"


def metrics(t):
    return ("suggestion P " + ratio(t["D"], t["D"]+t["I"]+t["U"]) +
            " recall " + ratio(t["D"], t["answerable"]) +
            f' lost {t["lost"]} gained {t["gained"]} | ask P ' + ratio(t["correct"], t["ask"]) +
            " recall " + ratio(t["correct"], t["empty"]) +
            " | unsupported " + ratio(t["unsupported"], t["empty"]) +
            f' quiet {t["quiet"]} indirect {t["found"]}/{t["indirect"]}')


def meets(a, n):
    return bool(n and a*100 >= 95*n)


def decision(groups):
    old, full = (groups["rivals"][k] for k in ("prior", "judge"))
    stress = groups["stress"]["judge"]
    return {
        "detection gain": full["correct"] > old["correct"] and 2*full["correct"] >= 3*old["correct"],
        "fewer unsupported": full["unsupported"] < old["unsupported"],
        "all successes kept": all(not (v["judge"]["lost"] or v["judge"]["lost_requests"])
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
    for site in SITES:
        g, _ = grade(values, pages, key, omit=site)
        print("Stress without", site, metrics(g["stress"]["judge"]))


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
                    require(all(a[k] == b[k] for k in CONTEXTS), "Decision drift at "+site)
            print("Rechecked", sum(map(len, inputs.values())), "questions in three settings and both ID orders")
    report(values, pages, key)
    if args.record:
        with RECORD.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{\n"+",\n".join(json.dumps(k)+":[\n"+",\n".join(json.dumps(row, separators=(",", ":"))
                      for row in rows)+"\n]" for k, rows in values.items())+"\n}\n")


if __name__ == "__main__":
    run()
