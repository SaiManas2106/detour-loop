"""Reconstruct and test the frozen answer-support check or recount the recorded decisions without network access."""
import argparse
from collections import Counter
import gzip
from io import BytesIO
import math
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.detail_panel import panel, require, sample
from tools import detail_eval as prior, fare_eval as main

PANEL = panel.DATA / "support-panel.json"
KEY = panel.DATA / "support-key.json"
RECORD = panel.DATA / "support-scores.json"
SITES = {
    "go": "https://www.go-ferry.com/help-center/faq/bookings-payments-and-offers",
    "ticket": "https://www.ferryhopper.com/en/faq/ferry-tickets-discounts",
    "payless": "https://paylessairportshuttle.com/faq/",
    "wcwr": "https://wcwr.com.au/faqs/",
    "easy": "https://www.easybus.com/faq/",
    "vent": "https://ventourisferries.com/en/faq/",
    "our": "https://www.ourbus.com/faq",
    "young": "https://young.scot/get-informed/young-scot-national-entitlement-card-frequently-asked-questions/",
    "cts": "https://cts.tbg.com.my/FAQ",
    "bus": "https://www.busonlineticket.com/faqs/"
}
HEADERS = {
    "go": (r'<h2 class="h4 mb-0">(.*?)</h2>', r'<div class="card-body">'),
    "ticket": (r'class="accordion__label">\s*<span>(.*?)</span>', r'<div class="accordion__text">'),
    "payless": (r'<summary>(.*?)</summary>', None),
    "wcwr": (r'<h2 [^>]*class="b-accordion-head__title">(.*?)</h2>', r'<div class="b-accordion-body">'),
    "easy": (r'<span class="vc_tta-title-text">(.*?)</span>', r'<div class="vc_tta-panel-body">'),
    "vent": (r'<span class="text-base lg:text-lg text-slate-900 font-EvertGreek-SemiBold">(.*?)</span>', None),
    "our": (r'<h2 class="m-0">(.*?)</h2>', r'<div class="collapse-content text-sm">'),
    "young": (r'<h2 class="wp-block-heading">(.*?)</h2>', "section"),
    "cts": (r'<a href="#" class="accordion-link">(.*?)</a>', r'<div class="(?:description-[0-9]+ )?description">'),
    "bus": (r'<span class="questionTitle">(.*?)</span>', r'<div [^>]*class="answer [^"]*faq-text-answer[^"]*">'),
}


def earlier():
    history = prior.earlier()
    history.update(r["normalized"] for batch in prior.locked()[0]["panel"].values() for r in batch["rows"])
    require(len(history) == 1383, "Changed historical coverage")
    return history


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq87-"+site+".html")).read_bytes()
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
    title, content = HEADERS[site]
    heads = list(re.finditer(title, text, re.S))
    for ix, head in enumerate(heads):
        q = panel.older.plain(head[1])
        q = re.sub(r"^\d+[.)]\s+", "", q)
        if "?" not in q:
            continue
        chunk = text[head.end():heads[ix+1].start() if ix+1 < len(heads) else None]
        if content == "section":
            inside = chunk + "</div>"
            wrapper = "div"
        elif content is None:
            inside = chunk
            wrapper = "details"
        else:
            start = re.search(content, chunk)
            require(start is not None, "Missing answer block at "+site+" "+str(ix+1))
            inside = chunk[start.end():]
            wrapper = "div"
        depth = 1
        for tag in re.finditer(r"</?"+wrapper+r"\b[^>]*>", inside, re.I):
            depth += -1 if tag[0].startswith("</") else 1
            if depth == 0:
                answer = inside[:tag.start()]
                if site == "bus":
                    answer = re.sub('<span class="answerCircle">A</span>', "", answer)
                if site == "cts":
                    answer = re.sub(r"^\s*<b>Answer:\s*", "<b>", answer)
                yield ix+1, q, panel.older.plain(answer).replace("\u200b", "").strip()
                break
        require(depth == 0, "Unclosed content at "+site)


def select(folder):
    history, records, sources = earlier(), {}, {}
    for site in SITES:
        record, pairs, new = sample(extract(site, fetch(site, folder)), history)
        require(record["pool"] >= 8 and record["counts"]["focus"] >= 4, "Insufficient coverage at "+site)
        history.update(new)
        records[site], sources[site] = record, pairs
    return dict(sources=SITES, panel=records), sources


PINS = {
    "answerability.py": "a7bf70ff167e069f5c6bc9bfd941d3abe7e2936123842bbf64d4f543b63bd6ef",
    "support_review.py": "774843e04a054cb1d9677e830cc11874eac00a827ca529b622b7b7082f819f48",
    "tools/detail_eval.py": "160a813295a03e83402d040c6e4a8f7afda9b2e3b405d62ba07dcc103005d6fb",
    "data/support-key.json": "2e6ae1db4f29ede8e28406d26da39a425efb1f9f3f5323ca2b81325404b26668",
    "data/support-panel.json": "7d4961a44f4716c699a2266458367594d24a61546109ca38bfd0ba242309c769",
    "detail_review.py": "3740684fc5c984059142edf4b1f2fdb0d95da72e240898fb6c9c2ff5266ee79f",
}
CONTEXTS = prior.CONTEXTS


def locked():
    main.pinned(PINS)
    pages = main.validate(json.loads(PANEL.read_bytes()), SITES, earlier())
    key = json.loads(KEY.read_bytes())
    require(key["triples"].keys() == SITES.keys(), "Different domains in key")
    for group in pages["panel"].values():
        require(group["pool"] >= 8 and group["counts"]["focus"] >= 4, "Not enough screen matches")
        for r in group["rows"]:
            require(len({r["a"], r["rival"], r["another"]}) == 3 and
                    len({r["position"], r["rival_position"], r["another_position"]}) == 3,
                    "Repeated comparison")
    return pages, key


def decision(q, lines, chosen, scores, spans):
    """Use only the texts, the proposal and frozen model outputs."""
    from detail_review import review
    from support_review import expand

    before = review(q, lines, chosen, scores)
    after = expand(before, q, lines, scores, lambda question, text: spans[text])
    require(before.visible == after.visible and before.scoped == after.scoped, "Lost earlier evidence")
    require(not before.paired or after.paired, "Lost a prior warning")
    signs = before.paired or all(max(*scores[k], spans[lines[k]]) < 0 for k in chosen)
    return [before.paired, signs, after.paired]


def scenario(q, passages, scores, margins, positions, *, together=False):
    """Test both assignments of opaque IDs and the order of the joint selection."""
    def run(order):
        keys = {p: chr(97+i) for i, p in enumerate(order)}
        lines = {k: passages[p] for p, k in keys.items()}
        current = {k: scores[p] for p, k in keys.items()}
        spans = {passages[p]: margins[p] for p in keys}
        if together:
            return decision(q, lines, list(lines), current, spans)
        return [decision(q, lines, [keys[p]], current, spans) for p in positions]

    forward = run(positions)
    require(forward == run(reversed(positions)), "Order-dependent decision")
    return forward


def calculate(groups, model=None, reader=None, saved=None):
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
            row["both"] = scenario(q, passages, scores, margins, CONTEXTS["rivals"], together=True)
            row["scores"] = [list(scores[k]) for k in range(3)]
            row["margins"] = margins
            results[site].append(row)
    return results


def grade(values, pages, key, method=2):
    groups, totals, changes, issues = prior.grade(values, pages, key, method)
    joint = totals["both"] = Counter()
    for site, rows in values.items():
        for row, truth in zip(rows, key["triples"][site], strict=True):
            flags, margins = row["both"], row["margins"]
            require(len(flags) == 3 and all(type(v) is bool for v in flags), "Bad joint decision")
            require(len(margins) == 3 and all(type(v) in (float, int) and math.isfinite(v) for v in margins),
                    "Bad reader output")
            if truth[1:] == "II":
                joint.update(I=1, old_I=int(flags[0]), new_I=int(flags[method]),
                             lost=int(flags[0] and not flags[method]), gained=int(flags[method] and not flags[0]))
    require(totals["neither"]["I"] == 2*joint["I"], "Changed missing-answer sample")
    return groups, totals, changes, issues


def release(groups, totals):
    primary = groups["all"]
    return (totals["neither"]["gained"] > 0 and primary["hits"] > 0 and
            primary["hits"]*primary["old_false"] >= primary["old_hits"]*primary["false"] and
            all(c["lost"] == c["added"] == c["uncertain"] == 0 for c in totals.values()))


def report(rows, pages, key):
    from tools.condition_eval import target
    from tools.request_eval import rates
    for method, name in ((1, "Three negative scores"), (2, "With subject and reply checks")):
        groups, totals, changes, issues = grade(rows, pages, key, method)
        print(name, rates(groups["all"]))
        c = groups["all"]
        print("Useful new prompts", c["gained"], "out of", c["gained"]+c["added_false"])
        for kind, counts in totals.items():
            print(kind, dict(counts))
        print("Changes as site, question, setting, passage and result", changes)
    for k in ("focus", "control", *SITES, *main.TOPICS.values()):
        if k in groups:
            print(k, rates(groups[k]))
    print("95% and no lost primary hit", target(groups["all"]))
    print("Optional use", release(groups, totals))
    print("One-based primary pair issues", json.dumps(issues))


def run():
    from semantic_review import Verifier
    from answerability import Reader
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--local", type=Path)
    source.add_argument("--online", action="store_true", help="Reconstruct from public FAQ pages")
    parser.add_argument("--models", type=Path, help="Local CPU model folder")
    parser.add_argument("--record", action="store_true", help="Write only if no record exists")
    args = parser.parse_args()
    pages, key = locked()
    require(not args.models or args.local or args.online, "Models need original texts")
    require(not args.record or args.models and not RECORD.exists(), "Keep the original record")
    values = None if args.record else json.loads(RECORD.read_bytes())
    if args.online or args.local:
        manifest, inputs = select(args.local)
        require(manifest == pages, "Source drift. Preserve the frozen result.")
        model = Verifier.open(args.models) if args.models else None
        current = calculate(inputs, model, Reader(args.models) if model else None, values)
        if args.record:
            values = current
        else:
            for site, batch in current.items():
                for a, b in zip(batch, values[site], strict=True):
                    require(all(a[k] == b[k] for k in (*CONTEXTS, "both")), "Decision drift at "+site)
            print("Rechecked", sum(map(len, inputs.values())), "questions in four settings and both ID orders")
    report(values, pages, key)
    if args.record:
        with RECORD.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{\n"+",\n".join(json.dumps(k)+":[\n"+",\n".join(json.dumps(row, separators=(",", ":"))
                      for row in rows)+"\n]" for k, rows in values.items())+"\n}\n")


if __name__ == "__main__":
    run()
