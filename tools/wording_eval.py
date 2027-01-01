"""Reconstruct and test the unfamiliar wording study or recount the recorded decisions without network access."""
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
from tools.wording_panel import HISTORY, earlier, earlier_sites, reconstruct, phrases, panel, require, sample
from tools import booking_eval as booking
from tools import fare_eval as main
from tools.condition_eval import target
from tools.request_eval import outcome, rates

PANEL = panel.DATA / "wording-panel.json"
KEY = panel.DATA / "wording-key.json"
RECORD = panel.DATA / "wording-scores.json"
SITES = {
    "bline": "https://www.blinetransit.com/frequently-asked-questions-plus",
    "tri": "https://www.trideltatransit.com/tri-myride-frequently-asked-questions/",
    "gwin": "https://www.gwinnettcounty.gov/government/departments/transportation/gwinnett-county-transit/frequently-asked-questions",
    "okin": "https://www.okinawa-shuttle.co.jp/en/faq/",
    "seatac": "https://airportshuttleseatac.com/faq/",
    "flib": "https://www.flibco.com/en/faq",
    "fare": "https://www.shuttlefare.com/home/faq",
    "sdjr": "https://sdjr.co.uk/faqs",
    "philly": "https://phillyairportshuttles.com/faqs/",
    "tank": "https://www.tankbus.org/faq/",
    "go": "https://gocalgaryshuttles.com/faqs/",
    "nn": "https://nnrailway.co.uk/faq/"
}
HEADERS = {
    "bline": (r'<div class="accordion-header"[^>]*>(.*?)<span class="accordion-toggle"', r'<div class="accordion-content">'),
    "tri": (r'<div class="acc__title">\s*<h3>(.*?)</h3>', r'<div class="acc__panel">'),
    "gwin": (r'<span data-lfr-editable-id="accordion-header-[^"]*"[^>]*>(.*?)</span>', r'<div class="card-body"[^>]*>'),
    "okin": (r'<dt>(.*?)</dt>', r'<dd[^>]*>'),
    "seatac": (r'<h2 class="h3">(.*?)</h2>', r'<div class="pi-accordion-content">'),
    "flib": (r'views-field-title collapse-button"><span class="field-content">(.*?)</span>', r'<div class="field-content collapse-content">'),
    "fare": (r"<a class='faq-question'>\s*Q:\s*(.*?)</a>", r"<div class='faq-answer'>"),
    "sdjr": (r'<h5 class="mb-0">(.*?)</h5>', r'<div class="card-body">'),
    "philly": (r'<span class="ekit-accordion-title">(.*?)</span>', r'<div class="elementskit-card-body ekit-accordion--content">'),
    "tank": (r'<strong><em>([^<>]+\?)</em></strong>', r'<ul class="wp-block-list">'),
    "go": (r'<h3 class="e-n-accordion-item-title-text">(.*?)</h3>', r'<div [^>]*role="region"[^>]*>'),
    "nn": (r'<span class="fusion-toggle-heading">(.*?)</span>', r'<div class="panel-body toggle-content fusion-clearfix">'),
}
PINS = {
    "response_review.py": "f6443789459ca138f979ce59c7c04ad4b79cf292376c533b91fb7ddc35cfd29a",
    "tools/wording_panel.py": "1b8c68c471a4dcb4b8ba2b6dfbbe39ba692512c5a30531ac5bfbdc9abc2bee1b",
    "docs/wording-plan.md": "04dc682f494022c6d2d4c39ef4187bccb44809573af01b48c64688a10325410e",
    "data/wording-key.json": "5338d88eef08f5611d66c654bc6b89c1984eb1255e4a14c43f86adf57c4f9f57",
    "data/wording-panel.json": "f67774d24de1f612d129fcc13d4b9d9c92dfe0d6850db8de00954ef3ccc554c0",
    "booking_review.py": "0439d837609431a42007350f1cee2acfd03e710bb89e5e0d9dcae3264d9b9469",
    "tools/booking_audit.py": "a24599cae52fdba5d4a2cc096276f33ab0ad621e63c5e0607c8aff694ca3eaaa",
    "tools/implication_eval.py": "bf393df09ef202a60f79ee7410fe348d739caae6b81a48c7bcce10f6d2b1bfe5",
    "data/implication-scores.json": "5253f2fc12429ff61f8d5210b595a01c981b2cd9d6ebe23466704db8fa5a0f97",
}
CONTEXTS = booking.CONTEXTS


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq91-"+site+".html")).read_bytes()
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
    main.pinned(booking.PINS)
    pages = main.validate(json.loads(PANEL.read_bytes()), SITES, set())
    key = json.loads(KEY.read_bytes())
    require(pages["history"] == HISTORY and len(SITES) == 12, "Study changed")
    old = earlier_sites()
    domains = {urlsplit(u).hostname.removeprefix("www.") for u in SITES.values()}
    require(len(domains) == 12 and not old & domains, "Repeated website")
    require([u for u, k in pages["search"] if k in SITES] == list(SITES.values()), "Source order changed")
    for site, batch in pages["panel"].items():
        n = len(batch["rows"])
        require(5 <= n <= 10 and batch["counts"]["focus"] >= 2, "Wrong coverage")
        require(n == len(key["topics"][site]) == len(key["triples"][site]), "Bad key")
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
        ids, used, _ = earlier(folder)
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


def decision(q, lines, chosen, scores):
    """The middle flag is an explicit evidence attribution, never a prompt."""
    from booking_review import review
    from response_review import expand
    old = review(q, lines, [chosen], scores)
    new = expand(old, q, lines, scores)
    require(old.visible == new.visible and old.scoped == new.scoped, "Context changed")
    return [old.paired, new is not old and not new.paired, new.paired]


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


def subsets(rows, key):
    groups = {name: Counter(n=0, excluded=0) for name in ("conditional", "other questions")}
    for site, batch in rows.items():
        for i, row in enumerate(batch, 1):
            code = key["triples"][site][i-1][:2]
            group = groups["conditional" if i in key["conditions"][site] else "other questions"]
            if code in ("ID", "DI"):
                group.update(outcome(code, [(v[0], v[2]) for v in row["pair"]]))
            else:
                group["excluded"] += 1
    return groups


def release(groups, sides, indirect):
    c = groups["all"]
    d = indirect["three"]
    return (any(s["gained"] for s in sides.values()) or d["false"] < d["old_false"]) and (
        c["hits"] * c["old_false"] > c["old_hits"] * c["false"] and
        all(s["lost"] == s["added"] == s["uncertain"] == 0 for s in sides.values()))


def report(rows, pages, key):
    groups, sides, changes, issues, indirect = grade(rows, pages, key)
    c = groups["all"]
    print("All", rates(c))
    parts = subsets(rows, key)
    require(sum(parts.values(), Counter()) == c, "Subset mismatch")
    for k, v in parts.items():
        print(k, rates(v))
    for k in ("focus", "control"):
        print(k, rates(groups[k]))
    for k, v in sides.items():
        print(k, dict(v))
    print("Indirect by setting", json.dumps(indirect))
    print("Attributions, totals and matches", matches(rows, key))
    print("Changes as site, question, setting, passage and result", changes)
    for k in SITES:
        print(k, rates(groups[k]))
        print("Omit", k, rates(c-groups[k]))
    print("95% and no lost primary hit", target(c))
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
    parser.add_argument("--rebuild-history", type=Path, help="Reconstruct prior wording files from historical archives")
    args = parser.parse_args()
    if args.rebuild_history:
        reconstruct(args.rebuild_history)
        return
    pages, key = locked()
    require(not args.models or args.local or args.online, "Models need original texts")
    require(not args.record or args.models and args.local and not RECORD.exists(), "Keep the original record")
    values = None if args.record else json.loads(RECORD.read_bytes())
    if args.online or args.local:
        inputs = select(pages, args.local)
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
