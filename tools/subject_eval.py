"""Reconstruct and test the independent subject follow-up or recount the recorded decisions without network access."""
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
from tools.detail_panel import panel, require, sample
from tools import support_eval as prior, fare_eval as main

PANEL = panel.DATA / "subject-panel.json"
KEY = panel.DATA / "subject-key.json"
RECORD = panel.DATA / "subject-scores.json"
SITES = {
    "ic": "https://www.intercity.co.za/faq/",
    "sky": "https://www.bigskyintercity.co.za/frequently-asked-questions/",
    "lake": "https://parks.canada.ca/pn-np/ab/banff/visit/parkbus/louise/faq",
    "gc": "https://www.gcrailway.co.uk/visit/information/",
    "hill": "https://www.hillshuttle.com.au/faq.php",
    "oct": "https://octrr.org/faq/",
    "super": "https://supercat.ph/faqs-guidelines/",
    "black": "https://www.blackcat.co.nz/faq/",
    "island": "https://islanddirect.co.nz/faqs/",
    "full": "https://www.fullers.co.nz/help/faqs"
}
HEADERS = {
    "ic": (r'<h5 class="et_pb_toggle_title">(.*?)</h5>', r'<div class="et_pb_toggle_content clearfix">'),
    "sky": (r'<a class="elementor-toggle-title"[^>]*>(.*?)</a>', r'<div id="elementor-tab-content-[^"]*"[^>]*>'),
    "lake": (r'<summary>(.*?)</summary>', None),
    "gc": (r'<div class="e-n-accordion-item-title-text">(.*?)</div>', None),
    "hill": (r'<li><a href="#[^"]+">(.*?)</a>', r'<div>'),
    "oct": (r'<h5>(.*?)</h5>', r'<div class="content">'),
    "super": (r'<div class="e-n-accordion-item-title-text">(.*?)</div>', None),
    "black": (r'<h3 class="rank-math-question ">(.*?)</h3>', r'<div class="rank-math-answer ">'),
    "island": (r'<div class="vc_toggle_title"><h4>(.*?)</h4>', r'<div class="vc_toggle_content">'),
    "full": (r'<span class="accordion-title">(.*?)</span>', r'<div [^>]*class="accordion-panel"[^>]*>'),
}


def earlier():
    history = prior.earlier()
    history.update(r["normalized"] for batch in prior.locked()[0]["panel"].values() for r in batch["rows"])
    require(len(history) == 1506, "Changed historical coverage")
    return history


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq88-"+site+".html")).read_bytes()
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
            wrapper = "div"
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
    "subject_review.py": "714547a1163239921ebac2a7102fbe1b216aab0d26e82d2e46ba2de6f7a459f1",
    "data/subject-key.json": "67c1813f4c2e0aeaba0dcd43a0858b4ad565b84ab059e85b8b0cecbe4cff3058",
    "data/subject-panel.json": "2bd376bb99ca5d2422077def475c6e22303cebf4edee3d091c1eae92b9bd718c",
    "tools/support_eval.py": "2f7e309280abcfb583aeaf06481eec4f7771f637789ef5f3f23c8ca0f45c17fc",
    "data/support-scores.json": "05cbc7c06c1e34ca40ed16ae86331f27ecaf04490d48517ddd82452990fa2718",
    "docs/subject-plan.md": "c337f3ad9342541a802c13211419c76343bf0a3f42e4d324e1179b62f199c60d",
}
CONTEXTS = prior.CONTEXTS
grade, release = prior.grade, prior.release


def locked():
    main.pinned(PINS)
    pages = main.validate(json.loads(PANEL.read_bytes()), SITES, earlier())
    key = json.loads(KEY.read_bytes())
    require(key["triples"].keys() == SITES.keys(), "Different domains in key")
    require(len(SITES) == 10 and not set(SITES.values()) & set(prior.SITES.values()), "Different panel required")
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
    from subject_review import expand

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
    prior.report(values, pages, key)
    groups = grade(values, pages, key)[0]
    from tools.request_eval import rates
    for site in SITES:
        print(site, rates(groups[site]))
    if args.record:
        with RECORD.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{\n"+",\n".join(json.dumps(k)+":[\n"+",\n".join(json.dumps(row, separators=(",", ":"))
                      for row in rows)+"\n]" for k, rows in values.items())+"\n}\n")


if __name__ == "__main__":
    run()
