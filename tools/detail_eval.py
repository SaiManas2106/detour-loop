"""Reconstruct and test the missing-answer challenge or recount the recorded decisions without network access."""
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
from tools.detail_panel import earlier, panel, require, sample
from tools import fare_eval as main

PANEL = panel.DATA / "detail-panel.json"
KEY = panel.DATA / "detail-key.json"
RECORD = panel.DATA / "detail-scores.json"
SITES = {
    "dc": "https://www.liftfaqs.dc.gov/",
    "hopper": "https://www.airporthopper.ie/faq",
    "hover": "https://www.hovertravel.co.uk/faqs/on-the-day-travel-planning/",
    "hy": "https://www.hylinecruises.com/faqs/",
    "swan": "https://www.swanagerailway.co.uk/faqs",
    "alaska": "https://www.alaskatrain.com/faq/",
    "peak": "https://www.mountainshuttle.com/planning-your-trip/faq/",
    "sea": "https://seastreak.com/what-to-know/faq/ticketing/",
}
HEADERS = {
    "dc": (r'<summary>(.*?)</summary>', None),
    "hopper": (r'<button class="accordion-button [^>]+>\s*<p>(.*?)</p>', r'<div class="accordion-body">'),
    "hover": (r'<div class="raptor-accordion__tab">(.*?)</div>', r'<div class="raptor-accordion__panel [^"]*">'),
    "hy": (r'<button type="button" class="wp-block-button__link wp-element-button">(.*?)</button>', r'<div class="block-content">'),
    "swan": (r'aria-controls="collapse-\d+-\d+">(.*?)</a>', r'<div class="card-body">'),
    "alaska": (r'<span class="kt-blocks-accordion-title">(.*?)</span>', r'<div class="kt-accordion-panel-inner">'),
    "peak": (r'<summary>(.*?)</summary>', None),
    "sea": (r'<h3 class="faq-item-heading [^"]*"><span>(.*?)</span>', r'<div class="faq-answer">'),
}


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq86-"+site+".html")).read_bytes()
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
        if content is None:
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
                yield ix+1, q, panel.older.plain(inside[:tag.start()]).replace("\u200b", "").strip()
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
    "detail_review.py": "3740684fc5c984059142edf4b1f2fdb0d95da72e240898fb6c9c2ff5266ee79f",
    "tools/detail_panel.py": "78cc02f6b69e1fdc0634112a7b58953643b132ef61fc997c756ca3437d4acc50",
    "data/detail-key.json": "e32272bb95b235601a6f7924329351d1f27faa2f54ee84e8e589f471bc24fb13",
    "data/detail-panel.json": "5ea626d2673821e780f223901133384a28a0201b150c68950f3505098317d570",
    "answer_roles.py": "2f7d9d14e61a7dd04b21bd7bc78b4252437348bfdab6e10a27507e6c5a39d341",
    "semantic_review.py": "8360f5a81734abf7a0e080ac740194b7990c759d8a2e832ffc6932ad573cc039",
}
CONTEXTS = {"pair": (0, 1), "rivals": (1, 2), "three": (0, 1, 2)}


def locked():
    main.pinned(PINS)
    pages = main.validate(json.loads(PANEL.read_bytes()), SITES, earlier())
    key = json.loads(KEY.read_bytes())
    require(key["triples"].keys() == SITES.keys(), "Different domains in key")
    for group in pages["panel"].values():
        require(group["counts"]["focus"] >= 4, "Not enough screen matches")
        for r in group["rows"]:
            require(len({r["a"], r["rival"], r["another"]}) == 3 and
                    len({r["position"], r["rival_position"], r["another_position"]}) == 3,
                    "Repeated comparison")
    return pages, key


def decision(q, lines, chosen, scores):
    """No page, passage labels, order metadata or topic enters a decision."""
    from answer_roles import review as baseline
    from detail_review import review
    from semantic_review import stronger

    before = baseline(q, lines, [chosen], scores)
    after = review(q, lines, [chosen], scores)
    require(before.visible == after.visible and before.scoped == after.scoped, "Lost earlier evidence")
    require(before.paired or not after.paired, "Unexpected new prompt")
    eligible = ((before.checks.missing or before.checks.outside) and before.compare is None
                and not before.scoped.prompts and before.scoped.preferred is None)
    rank_only = before.paired and not (
        eligible and len(lines) > 1 and all(stronger(scores[k], scores[chosen]) for k in lines if k != chosen))
    return [before.paired, bool(rank_only), after.paired]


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
    """Report separate denominators for each comparison. Never pool dependent repetitions."""
    from semantic_review import pair

    projected = {}
    two = {"topics": key["topics"], "pairs": {}}
    totals, changes = {name: Counter() for name in (*CONTEXTS, "neither")}, []
    require(values.keys() == pages["panel"].keys() == key["triples"].keys(), "Different operator sets")
    for site, rows in values.items():
        projected[site], two["pairs"][site] = [], []
        for i, (record, truth) in enumerate(zip(rows, key["triples"][site], strict=True), 1):
            require(len(truth) == len(record["scores"]) == 3 and set(truth) <= set("DIU"), "Bad triple")
            for scores in record["scores"]:
                pair(scores)
            for name, positions in CONTEXTS.items():
                for j, flags in zip(positions, record[name], strict=True):
                    require(len(flags) == 3 and all(type(v) is bool for v in flags), "Bad decision")
                    old, new, label = flags[0], flags[method], truth[j]
                    count = Counter({label: 1, "old_"+label: int(old), "new_"+label: int(new)})
                    if old != new:
                        change = ({"I": "lost", "D": "avoided"} if old else
                                  {"I": "gained", "D": "added"}).get(label, "uncertain")
                        count[change] += 1
                        changes.append((site, i, name, j+1, change))
                    totals[name].update(count)
                    if name == "rivals" and truth[1:] == "II":
                        totals["neither"].update(count)
            two["pairs"][site].append(truth[:2])
            projected[site].append(dict(scores=record["scores"][:2],
                                        challenge=[[v[0], v[method]] for v in record["pair"]]))
    groups, _, issues = main.grade(projected, pages, two)
    return groups, totals, changes, issues


def release(groups, totals):
    return (groups["focus"]["avoided_false"] > 0 and
            all(c["lost"] == c["added"] == c["uncertain"] == 0 for c in totals.values()))


def report(rows, pages, key):
    from tools.condition_eval import target
    from tools.request_eval import rates
    for method, name in ((1, "Rank alone"), (2, "Rank and supporting fact")):
        groups, totals, changes, issues = grade(rows, pages, key, method)
        print(name, rates(groups["focus"]))
        for kind, counts in totals.items():
            print(kind, dict(counts))
        print("Changes as site, question, setting, passage and result", changes)
    for k in ("control", "all", *SITES, *main.TOPICS.values()):
        if k in groups:
            print(k, rates(groups[k]))
    print("95% and no lost primary hit", target(groups["focus"]))
    print("Release gate for this panel", release(groups, totals))
    print("One-based primary pair issues", json.dumps(issues))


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
