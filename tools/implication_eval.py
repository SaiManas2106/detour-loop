"""Reconstruct and test the transaction evidence study or recount the recorded decisions without network access."""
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
from tools.booking_panel import panel, require, sample
from tools import booking_eval as booking
from tools import fare_eval as main
from tools.condition_eval import target
from tools.request_eval import rates

PANEL = panel.DATA / "implication-panel.json"
KEY = panel.DATA / "implication-key.json"
RECORD = panel.DATA / "implication-scores.json"
SITES = {
    "mull": "https://sealifemull.co.uk/faq/",
    "anc": "https://anchoragetrolley.com/faqs/",
    "city": "https://www.cityexperiences.com/city-experiences-faqs/",
    "nrc": "https://niagararivercruises.us/faq/",
    "rein": "https://www.reindeershuttle.com/faq/",
    "whistler": "https://www.whistlershuttle.com/faq",
    "rider": "https://www.airportshuttler.com/faq-s",
    "speed": "https://speedysbvi.com/ffrequently-asked-questions-speedys"
}
HEADERS = {
    "mull": (r'<a class="elementor-toggle-title"[^>]*>(.*?)</a>', r'<div id="elementor-tab-content-[^"]*"[^>]*>'),
    "anc": (r'<span class="wp-block-accordion-heading__toggle-title">(.*?)</span>', r'<div aria-labelledby="accordion-item-[^"]*"[^>]*>'),
    "city": (r'<div class="vc_toggle_title"><h4>(.*?)</h4>', r'<div class="vc_toggle_content">'),
    "nrc": (r'<button [^>]*aria-expanded="false">(.*?)</button>', r'<li hidden class="prose section-content[^"]*">'),
    "rein": (r'<h4 class="advgb-accordion-header-title"[^>]*>(.*?)</h4>', r'<div class="advgb-accordion-body"[^>]*>'),
    "whistler": (r'<h4 itemprop="name">(.*?)</h4>', r'<div class="dipl_answer_wrapper"[^>]*>'),
    "rider": (r'<h3 [^>]*data-hook="title">(.*?)</h3>', r'<div style="height:0;overflow:hidden"[^>]*>'),
    "speed": (r'<span class="accordion-item__title">(.*?)</span>', r'<div\s+class="accordion-item__dropdown[^"]*"[^>]*>'),
}


def earlier():
    known = booking.earlier()
    known.update(r["normalized"] for batch in booking.locked()[0]["panel"].values() for r in batch["rows"])
    require(len(known) == 1759, "Changed earlier question pool")
    return known


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq90-"+site+".html")).read_bytes()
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
            inside = chunk
            wrapper = "details"
        else:
            start = re.search(content, chunk)
            require(start is not None, "Missing answer block at "+site+" "+str(ix+1))
            inside = chunk[start.end():]
            wrapper = "li" if content.startswith("<li ") else "div"
        depth = 1
        for tag in re.finditer(r"</?"+wrapper+r"\b[^>]*>", inside, re.I):
            depth += -1 if tag[0].startswith("</") else 1
            if depth == 0:
                answer = inside[:tag.start()]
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
    "implication_review.py": "cc9de915120fc947706bb061ee1944a9b6dd366d450f8a13cf8eda136a0c4924",
    "docs/implication-plan.md": "be93bfbfa3150ec11dbbf5a2042f1cb45e96ce5a1e31c06d2392e713a4da95f4",
    "tools/booking_eval.py": "7689cfdb77096491a9e2b91f5acf120e1ddcc23083af80b96e446d6bfe1053cb",
    "data/booking-scores.json": "81e2815e508209088dd427be2e14320d9084b1343d32a9742f0c3484371cf785",
    "data/implication-key.json": "e3725856ca04c966ad470a46a7d59ba76a8ec61ef7f1d6f41acb399e86e8085b",
    "data/implication-panel.json": "112a490e3c63d4f4eca14cecb8ec8c366857b5efd143ae4d32cfb432f59dca11",
}
CONTEXTS = booking.CONTEXTS


def locked():
    main.pinned(PINS)
    pages = main.validate(json.loads(PANEL.read_bytes()), SITES, earlier())
    key = json.loads(KEY.read_bytes())
    require(len(SITES) == 8 and key["triples"].keys() == SITES.keys() == key["indirect"].keys(), "Bad sites")
    for site, batch in pages["panel"].items():
        require(batch["counts"]["focus"] >= 4, "Too few booking questions")
        rows = batch["rows"]
        require(len(rows) == len(key["topics"][site]) == len(key["triples"][site]), "Check key")
        for r in rows:
            require(len({r["a"], r["rival"], r["another"]}) == 3 and
                    len({r["position"], r["rival_position"], r["another_position"]}) == 3,
                    "Repeated comparison")
        for i, j in key["indirect"][site]:
            require(1 <= i <= len(rows) and 1 <= j <= 3 and key["triples"][site][i-1][j-1] == "D",
                    "Indirect answer must address the request")
    return pages, key


def decision(q, lines, chosen, scores):
    """The middle flag records a text match for diagnosis. It is never a prompt."""
    from booking_review import review
    from implication_review import evidence, expand

    before = review(q, lines, [chosen], scores)
    after = expand(before, q, lines, scores)
    require(before.visible == after.visible and before.scoped == after.scoped, "Lost earlier evidence")
    require(before.paired or not after.paired, "Unexpected new prompt")
    return [before.paired, bool(evidence(q, lines[chosen])), after.paired]


def scenario(q, passages, scores, positions):
    """Give each selection opaque local IDs and repeat with the opposite assignment."""
    def run(order):
        keys = {p: chr(97+i) for i, p in enumerate(order)}
        lines = {k: passages[p] for p, k in keys.items()}
        current = {k: scores[p] for p, k in keys.items()}
        return [decision(q, lines, keys[p], current) for p in positions]

    forward = run(positions)
    require(forward == run(reversed(positions)), "Order-dependent decision")
    return forward


def calculate(groups, model=None, saved=None):
    results = {}
    for site, batch in groups.items():
        results[site] = []
        for i, (q, passages) in enumerate(batch):
            if model is not None:
                scores = model.scores(q, dict(enumerate(passages)))
            else:
                scores = saved[site][i]["scores"]
            row = {name: scenario(q, passages, scores, ids) for name, ids in CONTEXTS.items()}
            row["scores"] = [list(scores[k]) for k in range(3)]
            results[site].append(row)
    return results


def matches(rows, key):
    counts, matched = Counter(), Counter()
    for site, batch in rows.items():
        for i, row in enumerate(batch, 1):
            for j, (label, flags) in enumerate(zip(key["triples"][site][i-1], row["three"], strict=True), 1):
                if [i, j] in key["indirect"][site]:
                    label = "indirect"
                counts[label] += 1
                matched[label] += int(flags[1])
    return counts, matched


def grade(values, pages, key):
    return booking.grade(values, pages, key, method=2)


def release(groups, sides, indirect):
    c = groups["all"]
    d = indirect["three"]
    return (d["false"] < d["old_false"] and c["hits"] > 0
            and c["hits"]*c["old_false"] >= c["old_hits"]*c["false"]
            and all(s["lost"] == s["added"] == s["uncertain"] == 0 for s in sides.values()))


def report(rows, pages, key):
    groups, sides, changes, issues, indirect = grade(rows, pages, key)
    print("Transaction evidence", rates(groups["all"]))
    for kind, counts in sides.items():
        print(kind, dict(counts))
    print("Indirect by setting", json.dumps(indirect))
    print("Text alone, totals and matches", matches(rows, key))
    print("Changes as site, question, setting, passage and result", changes)
    for k in ("focus", "control", *main.TOPICS.values(), *SITES):
        if k in groups:
            print(k, rates(groups[k]))
    for site in SITES:
        print("Omit", site, rates(groups["all"]-groups[site]))
    print("95% and no lost primary hit", target(groups["all"]))
    print("Held-out part of release check", release(groups, sides, indirect))
    print("Primary issues by site and one-based row", json.dumps(issues))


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
    require(not args.record or args.models and not RECORD.exists(), "Keep the original record")
    values = None if args.record else json.loads(RECORD.read_bytes())
    if args.online or args.local:
        manifest, inputs = select(args.local)
        require(manifest == pages, "Source drift. Preserve the frozen result.")
        model = Verifier.open(args.models) if args.models else None
        current = calculate(inputs, model, values)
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
