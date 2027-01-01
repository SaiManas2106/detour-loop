"""Reconstruct and test the missing-answer comparison or recount the recorded decisions without network access."""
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
from tools.wording_panel import earlier_sites, phrases, panel, require, sample
from tools import pointer_eval as previous
from tools import fare_eval as main
from evidence_pointer import locate
from semantic_review import pair
from passage_support import compare
import math


PANEL = panel.DATA / "absence-sources.json"
KEY = panel.DATA / "absence-key.json"
RECORD = panel.DATA / "absence-scores.json"
SITES = {
    "searoad": "https://www.searoad.com.au/ferry/faqs/onboard-facilities",
    "peak": "https://www.peakrail.co.uk/steam-trains-peak-district-plan-your-visit/faqs-2/",
    "durham": "https://www.durhamregiontransit.com/travelling-with-us/on-demand-frequently-asked-questions/",
    "red": "https://redrocksshuttle.com/faq",
    "gorge": "https://www.lgsry.com/faqs/",
    "maryland": "https://wmsr.com/faq",
    "potomac": "https://potomaceagle.com/faqs/",
    "virginia": "https://www.virginiascenicrailway.com/faq/",
    "getty": "https://gettysburgrailway.com/faq/",
    "ferry": "https://www.ferrytravel.com/faqs.htm",
    "shuttle": "https://shuttlebus.co.nz/faq/",
    "minibus": "https://www.minibus.co.nz/faq/"
}
HEADERS = {
    "searoad": (r'<div class="accordion--question">(.*?)</div>', r'<div class="accordion--answer">'),
    "peak": (r'<strong class="schema-faq-question">(.*?)</strong>', r'<p class="schema-faq-answer">'),
    "durham": (r'<a [^>]*aria-controls="collapse_[^>]*role="button">(.*?)</a>', r'<div class="text">'),
    "red": (r'<div itemprop="name" class="faq-item-title">(.*?)</div>', r'<div [^>]*itemprop="acceptedAnswer"[^>]*>'),
    "gorge": (r'<span class="accordion-item__title">(.*?)</span>', r'<div\s+[^>]*data-sqsp-accordion-block-item-description[^>]*>'),
    "maryland": (r'<span class="accordion-item__title">(.*?)</span>', r'<div\s+[^>]*data-sqsp-accordion-block-item-description[^>]*>'),
    "potomac": (r'<h3[^>]*>(.*?)</h3>', None),
    "virginia": (r'<a href="#" class="acc_header">.*?<h3>(.*?)</h3>', r'<div class="acc_content">'),
    "getty": (r'<h3 class="e-n-accordion-item-title-text">(.*?)</h3>', r'<div role="region" aria-labelledby="e-n-accordion[^>]*>'),
    "ferry": (r'<button [^>]*aria-controls="collapse[^>]*>(.*?)</button>', r'<div class="pt-4">'),
    "shuttle": (r'<details>\s*<summary>(.*?)</summary>', r'<p>'),
    "minibus": (r'<h2>(.*?)</h2>', None),
}
PINS = {
    "data/absence-key.json": "ab9115a283b2fe0f5fbbca0926699e70e1f50f7a7260d427914401bf89b85619",
    "data/absence-sources.json": "0bfc6aa8346f5c40f1b2a21ffd44d2107b36116cdf619260a181431ffd0dff67",
    "docs/passage-support-plan.md": "d2944405f5bd6212d5ec3c4aad9fab8ad210f35f0834e27f19df36db7f8b32b3",
    "tools/fit_passages.py": "813928ff944217a722cfb784362b6434c6893dee42e777dca793e5a56e2b3b35",
    "data/support-fit.json": "67527f42f5753aa4cb20cfea3d9e3a7cd827c90e8772f6b394f075570c00f8ca",
    "passage_support.py": "a956ad8677bb0e8ec7f2a9d3aebe61e8c9d8107366702dc6e5ead86945cb00c2",
    "tools/pointer_eval.py": "db0708be7cf0ac1cd8afe8ea5a946d03c8159ade16828932c7524f2ebaf977d9",
    "tools/review_question.py": "7daa7db559b43a310f14262c2ed7d4c48e9bb2265b6f0f8c39832f78cab925fb"
}
CONTEXTS = {"three": (0, 1, 2), "pair": (0, 1), "rivals": (1, 2)}


def history(folder):
    pages, _ = previous.locked()
    ids, used = previous.history(folder)
    for site, batch in previous.select(pages, folder).items():
        for (q, _), row in zip(batch, pages["panel"][site]["rows"], strict=True):
            ids.add(row["normalized"])
            used.update(phrases(q))
    require(len(ids) == 2004 and len(used) == 7525, "History changed")
    return ids, used


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq93-"+site+".html")).read_bytes()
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
                stop = "</div>" if site in ("potomac", "minibus") else '<hr '
                require(stop in chunk, "Missing end of FAQ")
                chunk = chunk.split(stop, 1)[0]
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
    require(len(SITES) == 12, "Study changed")
    old = earlier_sites() | {urlsplit(u).hostname.removeprefix("www.") for u in (*previous.SITES.values(), *previous.previous.SITES.values())}
    domains = {urlsplit(u).hostname.removeprefix("www.") for u in SITES.values()}
    require(len(domains) == 12 and not old & domains, "Repeated website")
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
    """Run both methods without any labels or operator metadata. Repeat under new IDs."""
    def run(order):
        keys = {p: chr(97+i) for i, p in enumerate(order)}
        lines = {k: passages[p] for p, k in keys.items()}
        current = {k: scores[p] for p, k in keys.items()}
        spans = {k: margins[p] for p, k in keys.items()}
        old = locate(q, lines, current, spans)
        new = compare(q, lines, current, spans)
        reverse = {v: k for k, v in keys.items()}
        record = [reverse[old.line] if old else None, reverse.get(new.line), new.status, new.basis]
        if positions == CONTEXTS["pair"]:
            from tools.review_question import intent_view
            record.append([intent_view(q, lines, [keys[p]], current, coverage=True)[0].paired for p in positions])
        return record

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


def grade(values, pages, key, omit=None, conditional=None):
    """Keep the repeated settings distinct. U counts against precision, never as a confirmed gap."""
    require(values.keys() == pages["panel"].keys(), "Bad sites")
    names = ("vote", "candidate", "ask_only")
    groups = {c: {m: Counter() for m in names} for c in (*CONTEXTS, "stress")}
    warnings = Counter()
    for site, batch in values.items():
        if site == omit:
            continue
        for i, (row, labels) in enumerate(zip(batch, key["triples"][site], strict=True), 1):
            if conditional is not None and (i in key["conditions"][site]) != conditional:
                continue
            require(len(labels) == len(row["scores"]) == len(row["margins"]) == 3 and set(labels) <= set("DIU"),
                    "Wrong record shape")
            require(all(pair(s) for s in row["scores"]) and all(math.isfinite(v) for v in row["margins"]),
                    "Bad input scores")
            for c, positions in CONTEXTS.items():
                old, new, status, reason = row[c][:4]
                require(old in (*positions, None) and new in (*positions, None), "Bad suggestion ID")
                require(status in ("inspect", "abstain", "ask") and (status == "inspect") == (new is not None)
                        and (status == "ask") == (reason == "all_weak"), "Bad decision")
                sufficient = {j for j in positions if labels[j] == "D"}
                empty = all(labels[j] == "I" for j in positions)
                implied = {j for j in positions if [i, j+1] in key["indirect"][site]}
                for method, choice in zip(names, (old, new, None if status == "ask" else old)):
                    ask = method != "vote" and status == "ask"
                    abstain = not ask and choice is None
                    tally = Counter(n=1, answerable=int(bool(sufficient)), empty=int(empty),
                                    lost=int(old in sufficient and choice not in sufficient),
                                    gained=int(old not in sufficient and choice in sufficient),
                                    ask=int(ask), correct=int(ask and empty), wrong=int(ask and bool(sufficient)),
                                    unsupported=int(empty and choice is not None), abstain=int(abstain),
                                    quiet=int(empty and abstain), indirect=int(bool(implied)), found=int(choice in implied))
                    if choice is not None:
                        tally[labels[choice]] += 1
                    groups[c][method].update(tally)
                    if c != "three":
                        groups["stress"][method].update(tally)
            flags = row["pair"][4]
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
    t = groups["stress"]["candidate"]
    request = meets(t["correct"], t["ask"])
    results = {}
    for method in ("candidate", "ask_only"):
        fewer = groups["rivals"][method]["unsupported"] < groups["rivals"]["vote"]["unsupported"]
        kept = all(groups[c][method]["lost"] == 0 for c in CONTEXTS)
        target = all(meets(a["D"], a["D"]+a["I"]+a["U"]) for a in (groups[c][method] for c in CONTEXTS))
        results[method] = bool(kept and request and fewer and (target or method == "ask_only"))
    return results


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
        print("Stress without", site, metrics(g["stress"]["candidate"]))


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
        current = calculate(inputs, model, values, Reader(args.models) if model else None)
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
