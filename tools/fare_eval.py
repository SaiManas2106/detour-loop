"""Reconstruct the additional fare FAQs or recount the recorded decisions without network access."""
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
from tools.policy_panel import earlier, panel, require, sample

PANEL = panel.DATA / "fare-panel.json"
KEY = panel.DATA / "fare-key.json"
RECORD = panel.DATA / "fare-scores.json"
SITES = {
    "alameda": "https://www.alamedactc.org/programs-projects/studentpass/faq",
    "chester": "https://www.cheshirewestandchester.gov.uk/residents/transport-and-roads/public-transport/concessionary-travel/concessionary-travel-faqs",
    "nightjet": "https://www.nightjet.com/en/buchung/faq/buchung-im-nightjet.html",
    "roro": "https://wantasroro.com/info/faq",
    "eastcoast": "https://eastcoastheritagerail.com.au/frequently-asked-questions-faqs/",
    "sky": "https://www.skydrive.co.nz/help/",
    "oxford": "https://www.citysightseeingoxford.com/info/frequently-asked-questions/",
    "steam": "https://steamdreams.co.uk/frequently-asked-questions/"
}
SELECT = {
    "alameda": (r'<span class="ac_title_class">(.*?)</span>', r'<div class="wpsm_panel-body">'),
    "chester": (r'<h3>(.*?)</h3></button>', r'<div [^>]*data-reach-accordion-panel[^>]*>'),
    "nightjet": (r'<span class="expandable__title"><strong>(.*?)</strong>', r'<div class="expandable__body">'),
    "roro": (r'<details class="qa"><summary>(.*?)</summary>', r'<div class="ans">'),
    "eastcoast": (r'<a class="elementor-toggle-title"[^>]*>(.*?)</a>', r'<div [^>]*class="elementor-tab-content[^"]*"[^>]*>'),
    "sky": (r'<a [^>]*class="[^"]*toggle-heading"[^>]*>(.*?)</a>', r'<div [^>]*role="region"[^>]*>'),
    "oxford": (r'<div class="faq__header">\s*<h3>(.*?)</h3>', r'<div class="faq__content">'),
    "steam": (r'<div class="accordion-title"><p[^>]*>(.*?)</p>', r'<div class="accordion-content">'),
}


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq84-"+site+".html")).read_bytes()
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


TOPICS = dict(D="discount", I="inclusion", E="eligibility", B="booking", O="other")
PINS = {
    "fare_policy.py": "67feb1dd06b77505852fa51ef38b20bd7c8fb6309fc39da3077ac203f2bd218c",
    "tools/policy_panel.py": "d42a931f3297831dec70a48b63437a7688d9276674d6b863ce1e4486b1b6b034",
    "tools/answer_eval.py": "8567d604dafbae344019952a79e57474aaabbab31a397e993831e34f804bfa6a",
    "data/fare-key.json": "68860339d6dc79db8c30a9070e50bfcfca2b1fb89b25a0d064e47b0d4091f775",
    "data/fare-panel.json": "6b8ea6e5bb76149f0b1776162399b3490a2195d02a77087860a9de9ae39d9a6d",
}


def pinned(pins):
    for path, digest in pins.items():
        require(panel.digest((ROOT / path).read_text(encoding="utf-8")) == digest, "Changed input "+path)


def validate(pages, sites, history):
    require(sites == pages["sources"] and pages["panel"].keys() == sites.keys(), "Different operators")
    for site, data in pages["panel"].items():
        rows = data["rows"]
        require(data["pool"] >= 8 and len({r["a"] for r in rows}) == len(rows), "Incomplete pool")
        require(Counter(row["group"] for row in rows) == Counter(data["counts"]), "Sample changed")
        for r in rows:
            require(r["normalized"] not in history and r["a"] != r["rival"]
                    and r["position"] != r["rival_position"], "Repeated question or identical passages")
            history.add(r["normalized"])
    return pages


def locked():
    pinned(PINS)
    return validate(json.loads(PANEL.read_bytes()), SITES, earlier())


def calculate(groups, model=None, saved=None):
    """Only question and local texts go to the CPU scorers. Both policies use the same raw results."""
    import answer_roles
    import fare_policy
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
                new = fare_policy.review(q, lines, [side], scores)
                require(new.visible[:len(old.visible)] == old.visible and new.scoped == old.scoped, "Lost evidence")
                require(new.compare is None or new.compare in new.visible, "Invisible suggestion")
                flags.append([old.paired, new.paired])
            result[site].append(dict(scores=[list(scores[k]) for k in (0, 1)], challenge=flags))
    return result


def grade(values, pages, key):
    from semantic_review import pair
    from tools.request_eval import outcome
    require(values.keys() == pages["panel"].keys() == key["pairs"].keys() == key["topics"].keys(),
            "Changed set of operators")
    groups, sides, issues = {}, Counter(), {}
    for site, batch in values.items():
        iterate = zip(batch, pages["panel"][site]["rows"], key["pairs"][site], key["topics"][site], strict=True)
        for i, (item, info, code, label) in enumerate(iterate, 1):
            require(len(code) == 2 and set(code) <= set("DIU") and label in TOPICS, "Invalid key")
            require(len(item["scores"]) == len(item["challenge"]) == 2, "Two directions required")
            problems = []
            for truth, scores, flags in zip(code, item["scores"], item["challenge"], strict=True):
                pair(scores)
                require(len(flags) == 2 and all(type(flag) is bool for flag in flags), "Invalid decision")
                old, new = flags
                sides[truth] += 1
                sides["before_"+truth] += int(old)
                sides["after_"+truth] += int(new)
                if old != new and truth != "U":
                    change = ("gained" if new else "lost") if truth == "I" else ("new false" if new else "avoided")
                    sides[change] += 1
                    problems.append(change)
            if code in ("DI", "ID"):
                delta = outcome(code, item["challenge"])
                problems.extend(k for k, v in (("false", delta["false"]), ("miss", not delta["hits"])) if v)
            else:
                delta = Counter(excluded=1)
            part = info["group"]
            for name in ("all", part, site, TOPICS[label], site+"/"+part, TOPICS[label]+"/"+part):
                groups.setdefault(name, Counter()).update(delta)
            if problems:
                issues[f"{site}-{i}"] = problems
    return groups, sides, issues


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
    groups, sides, issues = grade(values, pages, json.loads(key_path.read_bytes()))
    if args.record:
        with result_path.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{\n"+",\n".join(json.dumps(k)+":[\n"+",\n".join(json.dumps(row, separators=(",", ":"))
                      for row in rows)+"\n]" for k, rows in values.items())+"\n}\n")
    for name in ("focus", "control", "all", *pages["sources"], *TOPICS.values()):
        if name in groups:
            print(name, rates(groups[name]))
    print("Every side", dict(sides))
    print("95% point target with no lost hits on screened pairs", target(groups["focus"]))
    print("One-based changes and errors", json.dumps(issues))


if __name__ == "__main__":
    evaluate(locked(), select, KEY, RECORD, __doc__)
