"""Reconstruct the independent follow-up or recount the recorded decisions without network access."""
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
from tools.policy_panel import panel, require, sample
from tools import discount_eval as extra, fare_eval as main

PANEL = panel.DATA / "fare-recheck-panel.json"
KEY = panel.DATA / "fare-recheck-key.json"
RECORD = panel.DATA / "fare-recheck-scores.json"
SITES = {
    "nyc": "https://www.ferry.nyc/about/faq/",
    "mag": "https://magneticislandferries.com.au/frequently-asked-questions/",
    "wight": "https://www.wightlink.co.uk/faq/tickets",
    "bc": "https://bcfconnector.com/travel-information/",
    "snow": "https://www.snowexpress.co.uk/faqs/",
    "shore": "https://www.nsas.com.au/faqs/",
}
SELECT = {
    "nyc": (r'<div class="vc_toggle_title"><h4>(.*?)</h4>', r'<div class="vc_toggle_content">'),
    "mag": (r'<summary>(.*?)</summary>', r'<div class="faq-a">'),
    "wight": (r'<h3 [^>]+>(.*?)</h3>', r'<div data-accordion-component="AccordionItemPanel"[^>]*>'),
    "bc": (r'<span class="kt-blocks-accordion-title">(.*?)</span>', r'<div class="kt-accordion-panel-inner">'),
    "snow": (r'<summary\b[^>]*>(.*?)</summary>', r'<div class="prose [^"]*">'),
    "shore": (r'<summary>(.*?)</summary>', r'<div class="legacy-toggle-body">'),
}


def earlier():
    history = extra.earlier()
    history.update(r["normalized"] for batch in extra.locked()["panel"].values() for r in batch["rows"])
    require(len(history) == 1207, "Prior question set changed")
    return history


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq85-"+site+".html")).read_bytes()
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
    title, content = SELECT[site]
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
        depth = 1
        for tag in re.finditer(r"</?div\b[^>]*>", inside, re.I):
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
    "fare_guard.py": "02cbc335e2030fe7c3b8e5359d49a3db389f1b42a45295fc8dec829dd157eefb",
    "tools/discount_eval.py": "d8fc11ee4fb8e29191ee8d219ee39901fbc2e1e6d9d92a9b561b6bac3c2b6321",
    "tools/fare_eval.py": "0be764f475845bf74dc9ec382e7550eaa3f555cd7d53090a1114769059823ad8",
    "data/fare-recheck-key.json": "070faa570b1b3184f391e4240a2132676c5fc28dc4b70da0490907ef3b389069",
    "data/fare-recheck-panel.json": "970c06339c88d6fc2052b3c53594be5cc3966cdaf24e536b2b5638dea3fcbc8f",
}


def locked():
    main.pinned(PINS)
    return main.validate(json.loads(PANEL.read_bytes()), SITES, earlier())


def calculate(groups, model=None, saved=None):
    """Only question and local texts go to the CPU scorers. Both policies use the same raw results."""
    import answer_roles
    import fare_guard
    result = {}
    for site, batch in groups.items():
        result[site] = []
        for i, (q, passages) in enumerate(batch):
            lines = dict(enumerate(passages))
            if model is not None:
                scores = model.scores(q, lines)
            else:
                scores = dict(enumerate(saved[site][i]["scores"]))
            flags = []
            for side in range(2):
                old = answer_roles.review(q, lines, [side], scores)
                new = fare_guard.review(q, lines, [side], scores)
                require(new.visible[:len(old.visible)] == old.visible and new.scoped == old.scoped, "Lost evidence")
                require(new.compare is None or new.compare in new.visible, "Invisible suggestion")
                flags.append([old.paired, new.paired])
            result[site].append(dict(scores=[list(scores[k]) for k in (0, 1)], challenge=flags))
    return result


def evaluate(pages, select_fn, key_path, result_path, description):
    from semantic_review import Verifier
    from tools.condition_eval import target
    from tools.request_eval import rates
    parser = argparse.ArgumentParser(description=description)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--local", type=Path)
    source.add_argument("--online", action="store_true", help="Read original operator FAQ pages")
    parser.add_argument("--models", type=Path, help="Recompute both local scores")
    parser.add_argument("--record", action="store_true", help="Store numerical results once")
    args = parser.parse_args()
    require(not args.models or args.online or args.local, "Models need original texts")
    if args.record:
        require(args.models and not result_path.exists(), "Keep the original record")
    values = None if args.record else json.loads(result_path.read_bytes())
    if args.online or args.local:
        manifest, inputs = select_fn(args.local)
        require(manifest == pages, "A source changed. Preserve the frozen result.")
        model = Verifier.open(args.models) if args.models else None
        current = calculate(inputs, model, values)
        if args.record:
            values = current
        else:
            for site, batch in current.items():
                require([v["challenge"] for v in values[site]] == [v["challenge"] for v in batch],
                        "Decisions changed at "+site)
            print("Rechecked", sum(map(len, inputs.values())), "questions in both orders")
    groups, sides, issues = main.grade(values, pages, json.loads(key_path.read_bytes()))
    if args.record:
        with result_path.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{\n"+",\n".join(json.dumps(k)+":[\n"+",\n".join(json.dumps(row, separators=(",", ":"))
                      for row in rows)+"\n]" for k, rows in values.items())+"\n}\n")
    for name in ("focus", "control", "all", *pages["sources"], *main.TOPICS.values()):
        if name in groups:
            print(name, rates(groups[name]))
    print("Every side", dict(sides))
    print("95% point target with no lost hits on screened pairs", target(groups["focus"]))
    print("One-based changes and errors", json.dumps(issues))


if __name__ == "__main__":
    evaluate(locked(), select, KEY, RECORD, __doc__)
