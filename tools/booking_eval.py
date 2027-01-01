"""Reconstruct and test the booking and indirect-answer study or recount the recorded decisions without network access."""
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
from tools.booking_panel import earlier, panel, require, sample
from tools import detail_eval as prior, fare_eval as main
from tools.request_eval import rates
from tools.condition_eval import target

PANEL = panel.DATA / "booking-panel.json"
KEY = panel.DATA / "booking-key.json"
RECORD = panel.DATA / "booking-scores.json"
SITES = {
    "rath": "https://www.rathlin-ferry.com/faq",
    "egans": "https://www.eganscoachtravel.co.uk/Frequently-Asked-Questions",
    "canyon": "https://canyontransport.com/faq/",
    "west": "https://www.west-somerset-railway.co.uk/visitor-information/frequenlty-asked-questions/",
    "super": "https://www.supershuttle.co.nz/FAQ/",
    "gj": "https://travel.gjirafa.com/en/faq",
    "africa": "https://www.africanbus.com/faq",
    "inca": "https://incarail.com/en/help-center/frequent-questions",
    "via": "https://viaferry.com/faq/",
    "city": "https://citycabpr.com/frequently-asked-questions/",
    "matsu": "https://matsuba-taxi.com/en/faq.html",
    "koto": "https://kotobus-express.jp/en/faq/"
}
HEADERS = {
    "rath": (r'<div class="mud-expand-panel-text">(.*?)</div>', r'<div class="mud-collapse-container"[^>]*>'),
    "egans": (r'<h3 class="FAQQuestion"[^>]*>(.*?)</h3>', r'<p class="FAQAnswer">'),
    "canyon": (r'<i class="oew-accordion-icon-opened[^"]*"></i>\s*</span>(.*?)</div>', r'<div class="oew-accordion-content">'),
    "west": (r'<summary>(.*?)</summary>', None),
    "super": (r'<div class="faq-block">\s*<h4>(.*?)</h4>', ''),
    "gj": (r'aria-controls="faq-answer-[^"]+"><p class="text-sm">(.*?)</p>', r'<div class="rounded-b-2xl[^"]*"[^>]*>'),
    "africa": (r'<h5 class="title">(.*?)</h5>', r'<div class="faq-content">'),
    "inca": (r'<div class="TWxfm">(.*?)</div>', r'<div class="OFxKq">'),
    "via": (r'<span class="text-left">(.*?)</span>', None),
    "city": (r'<summary><h3>(.*?)</h3></summary>', None),
    "matsu": (r'<summary class="faq-question">(.*?)</summary>', None),
    "koto": (r'<dt>([^<]*?)</dt>(?=\s*<dd>\s*<div>)', r'<dd>\s*<div>'),
}


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq89-"+site+".html")).read_bytes()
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
            wrapper = "p" if content.startswith("<p ") else "div"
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
    "booking_review.py": "0439d837609431a42007350f1cee2acfd03e710bb89e5e0d9dcae3264d9b9469",
    "tools/booking_panel.py": "9f0a772e17451bdff483c53bf122ccfafca53256cd1b17bf879f934845cb521e",
    "docs/booking-plan.md": "7f6c3f2e0617607855ceb53e2392317ee1b851f09c59950426ef61803604afa3",
    "tools/subject_eval.py": "dee834051db97381d964d959ad7904c0f9e0edf7bb0b28e68f64716aaa4197e5",
    "data/subject-scores.json": "d59e8b6aa01fccb08d1ddd79e30fbadfca50b54bc2ee07c701899456e706926b",
    "data/booking-key.json": "56f298c0a58f3a7925b30f857e3105232938541dea4d514883c2e87f64135738",
    "data/booking-panel.json": "5e8fbdc423f4c28411201aa326ad236aa8b50a606c8eca88e87d2c21508b606e",
}
CONTEXTS = prior.CONTEXTS


def locked():
    main.pinned(PINS)
    pages = main.validate(json.loads(PANEL.read_bytes()), SITES, earlier())
    key = json.loads(KEY.read_bytes())
    require(len(SITES) == 12 and key["triples"].keys() == SITES.keys() == key["indirect"].keys(), "Bad sites")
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
    """No page, order information, topic or key reaches the editor."""
    from booking_review import expand
    from detail_review import review
    from fare_policy import BOOK, NOTICE
    from semantic_review import stronger

    before = review(q, lines, [chosen], scores)
    after = expand(before, q, lines, scores)
    require(before.visible == after.visible and before.scoped == after.scoped, "Lost earlier evidence")
    require(before.paired or not after.paired, "Unexpected new prompt")
    cues = set(before.checks.missing + before.checks.outside)
    eligible = (bool(cues) and cues <= {BOOK, NOTICE} and before.compare is None
                and not before.scoped.prompts and before.scoped.preferred is None)
    rank_only = before.paired and not (
        eligible and all(stronger(scores[k], scores[chosen]) for k in lines if k != chosen))
    return [before.paired, rank_only, after.paired]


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


def grade(values, pages, key, method=2):
    groups, sides, changes, issues = prior.grade(values, pages, key, method)
    indirect = {name: Counter() for name in CONTEXTS}
    for site, pairs in key["indirect"].items():
        for i, j in pairs:
            for name, ids in CONTEXTS.items():
                if j-1 in ids:
                    flags = values[site][i-1][name][ids.index(j-1)]
                    indirect[name].update(n=1, old_false=int(flags[0]), false=int(flags[method]))
    return groups, sides, changes, issues, indirect


def release(groups, sides):
    c = groups["all"]
    booking = groups.get("booking", Counter())
    return (booking["avoided_false"] > 0 and c["hits"]*c["old_false"] > c["old_hits"]*c["false"]
            and all(s["lost"] == s["added"] == s["uncertain"] == 0 for s in sides.values()))


def report(rows, pages, key):
    for method, name in ((1, "Rank alone"), (2, "Booking facts")):
        groups, sides, changes, issues, indirect = grade(rows, pages, key, method)
        print(name, rates(groups["all"]))
        for kind, counts in sides.items():
            print(kind, dict(counts))
        print("Indirect by setting", json.dumps(indirect))
        print("Changes as site, question, setting, passage and result", changes)
    for k in ("focus", "control", *main.TOPICS.values(), *SITES):
        if k in groups:
            print(k, rates(groups[k]))
    for site in SITES:
        print("Omit", site, rates(groups["all"]-groups[site]))
    print("95% and no lost primary hit", target(groups["all"]))
    print("Held-out part of release check", release(groups, sides))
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
