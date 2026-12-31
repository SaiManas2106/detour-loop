"""Follow-up to the first requested-fact trial, with new sites and the same sampling rule."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from answer_roles import review
from semantic_review import Verifier, pair
from tools import request_eval as first

panel, require = first.panel, first.require
EXTRA, TOPICS = first.EXTRA, first.TOPICS
PANEL = panel.DATA / "answer-panel.json"
RECORD = panel.DATA / "answer-scores.json"
KEY = panel.DATA / "answer-key.json"
SITES = {
    "community": "https://www.communitytransit.org/questions",
    "go": "https://gowithus.com/faqs/",
    "hokuto": "https://www.hokto.co.jp/en/faq/",
    "shuttle": "https://airportshuttlebus.com.au/faqs/",
    "sit": "https://www.sitbusshuttle.com/en/faq-frequently-asked-questions/",
    "hannon": "https://hannoncoach.com/belfast-glasgow-faqs/"
}
MARKUP = {
    "community": (r'<span>([^<>]+\?)</span>', r'<div class="card-body[^"]*">'),
    "go": (r'<a class="elementor-toggle-title"[^>]*>(.*?)</a>', r'<div [^>]*class="elementor-tab-content[^"]*"[^>]*>'),
    "hokuto": (r'<dt class="faq-item__q">(.*?)</dt>', None),
    "hannon": (r'<span class="fusion-toggle-heading">(.*?)</span>', r'<div class="panel-body[^"]*">'),
    "shuttle": (r'<p><strong>(.*?)</strong>', None),
    "sit": (r'<div class="faq-single[^"]*"><h3>(.*?)</h3>', ""),
}


def earlier():
    known = first.earlier()
    known.update(row["normalized"] for v in first.locked()["panel"].values() for row in v["rows"])
    require(len(known) == 990, "Changed earlier panels")
    return known


def load(site, folder):
    if folder is not None:
        return (Path(folder)/("faq83-"+site+".html")).read_bytes()
    request = urllib.request.Request(SITES[site], headers={"User-Agent": "DetourLoop/1.0 (public FAQ research)"})
    with urllib.request.urlopen(request, timeout=40) as response:
        require(response.geturl() == SITES[site] and response.headers.get_content_type() == "text/html", "Unexpected page")
        raw = response.read(2400000)
    require(len(raw) < 2400000, "Large page")
    return raw


def extract(site, raw):
    if raw.startswith(b"\x1f\x8b"):
        from io import BytesIO
        with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
            raw = stream.read(2400000)
        require(len(raw) < 2400000, "Large compressed page")
    text = re.sub(r"<(script|style|svg)\b[^>]*>.*?</\1\s*>", "", raw.decode("utf-8-sig"), flags=re.I | re.S)
    title, content = MARKUP[site]
    heads = list(re.finditer(title, text, re.S))
    for ix, head in enumerate(heads):
        q = panel.older.plain(head[1])
        if "?" not in q:
            continue
        chunk = text[head.end():heads[ix+1].start() if ix+1 < len(heads) else None]
        if content is None:
            inside = (chunk.partition("</dd>")[0] if site == "hokuto"
                      else re.split(r"</div>|<hr\b", chunk, maxsplit=1)[0])
        else:
            start = re.search(content, chunk)
            require(start is not None, "Missing answer block at "+site)
            inside = chunk[start.end():]
            depth = 1
            for tag in re.finditer(r"</?div\b[^>]*>", inside, re.I):
                depth += -1 if tag[0].startswith("</") else 1
                if depth == 0:
                    inside = inside[:tag.start()]
                    break
            require(depth == 0, "Unclosed answer at "+site)
        yield ix+1, q, panel.older.plain(inside).replace("\u200b", "").strip()


def select(folder):
    known = earlier()
    records, sources = {}, {}
    for site in SITES:
        seen, rows, answers, skips = set(), [], [], []
        for pos, q, a in extract(site, load(site, folder)):
            if len(rows) >= panel.SIZE and not EXTRA.search(q):
                skips.append([pos, "outside extra screen"])
                continue
            key = panel.digest(panel.older.normalize(q))
            reason = ("duplicate question" if key in known else "duplicate answer" if a in seen
                      else "empty" if not a else "long" if len(q) > 2048 or len(a) > 4096 else None)
            if reason:
                skips.append([pos, reason])
                continue
            known.add(key)
            seen.add(a)
            rows.append(dict(position=pos, q=panel.digest(q), a=panel.digest(a), normalized=key))
            answers.append((q, a))
            if len(rows) == panel.SIZE + 8:
                break
        require(len(rows) >= panel.SIZE, "Incomplete "+site)
        pool = {i: {"text": a} for i, (_, a) in enumerate(answers[:panel.SIZE])}
        for i, (q, _) in enumerate(answers):
            order = [item["id"] for item in panel.wide_eval.bm25(q, pool)]
            rows[i]["alternative"] = next(k for k in order if k != i)
        records[site] = dict(rows=rows, skips=skips)
        sources[site] = answers
    return dict(sources=SITES, panel=records), sources


def locked():
    pins = {
        "answer_roles.py": "2f7d9d14e61a7dd04b21bd7bc78b4252437348bfdab6e10a27507e6c5a39d341",
        "tools/request_eval.py": "fcebfa4b1571fdda8d6d3c46ff5fb970e0a1ac5475643b5043607a0f49010b4e",
        "data/request-scores.json": "bf802da79df4c07146dda75763a457d93a885676bb54d465b304bcd45028dd1a",
        "data/answer-key.json": "12a09b68f03ea1ae6f80ede1d77d840b6f96018296efa164651874d7bc31f856",
        "data/answer-panel.json": "8704fe7da647e4cc158870ac44f285a4af1f1eaf2af3e66f909670e224a1f761",
    }
    for path, digest in pins.items():
        require(panel.digest((ROOT / path).read_text(encoding="utf-8")) == digest, "Changed input "+path)
    known = earlier()
    pages = json.loads(PANEL.read_bytes())
    require(SITES == pages["sources"] and pages["panel"].keys() == SITES.keys(), "Check sources")
    for site in SITES:
        rows = pages["panel"][site]["rows"]
        require(panel.SIZE <= len(rows) <= panel.SIZE + 8, "Unexpected sample size")
        require(len({row["a"] for row in rows}) == len(rows), "Repeated local answer")
        for i, row in enumerate(rows):
            require(row["normalized"] not in known and 0 <= row["alternative"] < panel.SIZE
                    and row["alternative"] != i, "Repeated question or wrong answer index")
            known.add(row["normalized"])
    require(len(known) == 1088, "Incorrect coverage")
    return pages


def questions(folder):
    pages, sites = select(folder)
    require(pages == locked(), "A site changed. Preserve the frozen panel.")
    groups = {}
    for site, batch in sites.items():
        rows = pages["panel"][site]["rows"]
        groups[site] = [(q, [a, batch[rows[i]["alternative"]][1]]) for i, (q,a) in enumerate(batch)]
    return groups


def flags(q, a, b, x, y):
    scores = {"p": x, "r": y}
    result = review(q, {"p": a, "r": b}, ["p"], scores)
    require(set(result.scoped.visible) <= set(result.visible), "Evidence disappeared")
    return [*first.challenge(q, a, b, x, y), result.paired]


def calculate(groups, verifier=None, stored=None):
    data = {}
    for name, items in groups.items():
        data[name] = []
        for i, (q, lines) in enumerate(items):
            if verifier is None:
                values = stored[name][i]["scores"]
            else:
                scores = verifier.scores(q, dict(enumerate(lines)))
                values = [list(scores[0]), list(scores[1])]
            decisions = [flags(q, lines[j], lines[1-j], values[j], values[1-j]) for j in (0,1)]
            data[name].append(dict(scores=values, challenge=decisions))
    return data


def grade(values, baseline=0):
    require(baseline in (0, 1), "Choose the trip policy or the first candidate")
    key = json.loads(KEY.read_bytes())
    require(values.keys() == key["pairs"].keys() == key["topics"].keys() == SITES.keys(), "Changed operators")
    totals, groups, issues = Counter(), {}, {}
    for site, batch in values.items():
        for i, (row, code, label) in enumerate(zip(batch, key["pairs"][site], key["topics"][site], strict=True)):
            require(len(code) == 2 and set(code) <= set("DIU") and label in TOPICS, "Invalid key")
            require(len(row["scores"]) == len(row["challenge"]) == 2, "Two directions required")
            for score, flags in zip(row["scores"], row["challenge"], strict=True):
                pair(score)
                require(len(flags) == 3 and all(type(f) is bool for f in flags), "Invalid flags")
            part = "initial" if i < panel.SIZE else "extra"
            comparison = [(v[baseline], v[2]) for v in row["challenge"]]
            delta = first.outcome(code, comparison) if sorted(code) == ["D", "I"] else Counter(excluded=1)
            totals.update(delta)
            for name in (site, part, TOPICS[label], "focused" if label != "O" else "unfocused"):
                groups.setdefault(name, Counter()).update(delta)
            problems = [k for k in ("false", "lost", "gained", "avoided_false", "added_false") if delta[k]]
            if delta["n"] and not delta["hits"]:
                problems.append("miss")
            if problems:
                issues[f"{site}-{i+1}"] = problems
    require(totals["n"] == 80 and totals["excluded"] == 18, "Changed primary subset")
    return groups, totals, issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--local", type=Path)
    source.add_argument("--online", action="store_true", help="Read the six public FAQ sites")
    parser.add_argument("--models", type=Path, help="Recompute with the two verified local models")
    parser.add_argument("--record", action="store_true", help="Write the first numerical result once")
    args = parser.parse_args()
    locked()
    read_all = args.online or args.local
    require(not args.models or read_all, "Fresh scores need original sources")
    if args.record:
        require(args.models and read_all and not RECORD.exists(), "Keep the original scores")
        data = calculate(questions(args.local), Verifier.open(args.models))
        grade(data)
        with RECORD.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{\n"+",\n".join(json.dumps(k)+":[\n"+",\n".join(json.dumps(row,separators=(",",":"))
                      for row in rows)+"\n]" for k,rows in data.items())+"\n}\n")
    else:
        data = json.loads(RECORD.read_bytes())
        if read_all:
            model = Verifier.open(args.models) if args.models else None
            fresh = calculate(questions(args.local), model, data)
            for k, items in fresh.items():
                require([v["challenge"] for v in data[k]] == [v["challenge"] for v in items], "Changed decisions")
            print("Rechecked 98 new questions and both directions")
    groups, totals, issues = grade(data)
    for k, counts in groups.items():
        print(k, first.rates(counts))
    _, other, _ = grade(data, baseline=1)
    print("New public questions", first.rates(totals))
    print("Against first candidate", first.rates(other))
    print("95% point target without a lost true challenge",
          first.previous.previous.target(totals) and not other["lost"])
    print("One-based case numbers", json.dumps(issues))


if __name__ == "__main__":
    main()
