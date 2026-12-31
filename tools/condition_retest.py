"""Fresh sources for the separately frozen condition interpreter. Never overwrite the first trial."""
import argparse
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from condition_review import challenge
from semantic_review import Verifier, pair
from tools import condition_eval as previous

panel = previous.panel
require = panel.require
PANEL = panel.DATA / "condition-retest.json"
RECORD = panel.DATA / "condition-retest-scores.json"
KEY = panel.DATA / "condition-retest-key.json"
SITES = {
    "cata": "https://www.cata.org/rider-tools/rider-guide/faqs",
    "manche": "https://www.manche-iles.com/en/faq/",
    "cat": "https://www.ferries.ca/thecat/faq",
    "coach": "https://www.dublincoach.ie/help-faq"
}
SELECT = {
    "cata": (r'<button[^>]*class="accordion-button[^"]*"[^>]*>(.*?)</button>', r'<div class="accordion-body[^"]*">'),
    "manche": (r'<summary>(.*?)</summary>', r'<div class="prose">'),
    "cat": (r'<h4 itemprop="name">(.*?)</h4>', r'<div class="answer"[^>]*>'),
    "coach": (r'<h3>([^<]*?)<div class="accordion__toggle">', r'<div class="accordion__body">'),
}


def earlier():
    pages, fiction = previous.locked()
    known = panel.prior()
    known.update(r["normalized"] for v in pages["panel"].values() for r in v["rows"])
    known.update(panel.digest(panel.older.normalize(q)) for group in fiction.values() for case in group
                 for q in case["questions"])
    require(len(known) == 822, "Check earlier panels")
    return known


def load(site, folder):
    if folder is not None:
        return (Path(folder)/("faq81-"+site+".html")).read_bytes()
    request = urllib.request.Request(SITES[site], headers={"User-Agent": "DetourLoop/1.0 (public FAQ research)"})
    with urllib.request.urlopen(request, timeout=40) as response:
        require(response.geturl() == SITES[site] and response.headers.get_content_type() == "text/html", "Unexpected page")
        raw = response.read(2400000)
    require(len(raw) < 2400000, "Large page")
    return raw


def extract(site, raw):
    text = raw.decode("utf-8-sig")
    text = re.sub(r"<(?:script|style|svg)\b[^>]*>.*?</(?:script|style|svg)>", "", text, flags=re.S | re.I)
    title, content = SELECT[site]
    heads = list(re.finditer(title, text, re.S))
    for ix, head in enumerate(heads):
        q = panel.older.plain(head[1])
        if "?" not in q:
            continue
        chunk = text[head.end():heads[ix+1].start() if ix+1 < len(heads) else None]
        start = re.search(content, chunk)
        if not start:
            continue
        inside = chunk[start.end():]
        depth = 1
        for tag in re.finditer(r"</?div\b[^>]*>", inside, re.I):
            depth += -1 if tag[0].startswith("</") else 1
            if depth == 0:
                yield ix+1, q, panel.older.plain(inside[:tag.start()]).replace("\u200b", "").strip()
                break


def select(folder):
    known = earlier()
    records, sources = {}, {}
    for site in SITES:
        seen, rows, answers, skips = set(), [], [], []
        for pos, q, a in extract(site, load(site, folder)):
            key = panel.digest(panel.older.normalize(q))
            reason = ("duplicate question" if key in known else "duplicate answer" if a in seen
                      else "empty" if not a else "long" if len(q)>2048 or len(a)>4096 else None)
            if reason:
                skips.append([pos, reason])
                continue
            known.add(key)
            seen.add(a)
            rows.append(dict(position=pos, q=panel.digest(q), a=panel.digest(a), normalized=key))
            answers.append((q,a))
            if len(rows) == panel.SIZE:
                break
        require(len(rows) == panel.SIZE, "Incomplete "+site)
        pool = {i: {"text": a} for i, (_, a) in enumerate(answers)}
        for i, (q, _) in enumerate(answers):
            order = [item["id"] for item in panel.wide_eval.bm25(q, pool)]
            rows[i]["alternative"] = next(k for k in order if k != i)
        records[site] = dict(rows=rows, skips=skips)
        sources[site] = answers
    return dict(sources=SITES, panel=records), sources


def locked():
    pins = {
        "condition_review.py": "c339d9baec833c1cc8d82ed8062b2177e7893b64ffe693ce0e0535c5b3de699e",
        "tools/condition_eval.py": "b4dd87336e7ad486998c84e94b694cddb81b735755d18122ec3b3dafaaee9a99",
        "data/condition-retest.json": "c209f7d8ac8230bf293a0e50042b760c8f999768a91c4a6add57323d8247801c",
        "data/condition-retest-key.json": "bb9be352e93dec8f7da25b8160beca565b727d37efdecfc69acd69667d57dbdb",
    }
    for path, digest in pins.items():
        require(panel.digest((ROOT / path).read_text(encoding="utf-8")) == digest, "Changed input "+path)
    known = earlier()
    pages = json.loads(PANEL.read_bytes())
    require(SITES == pages["sources"], "Check sources")
    for site in SITES:
        rows = pages["panel"][site]["rows"]
        require(len(rows) == panel.SIZE, "Check list")
        for i, row in enumerate(rows):
            require(row["normalized"] not in known and 0 <= row["alternative"] < panel.SIZE
                    and row["alternative"] != i, "Repeated question or wrong answer index")
            known.add(row["normalized"])
    require(len(known) == 882, "Incorrect coverage")
    return pages


def questions(folder):
    pages, sites = select(folder)
    require(pages == locked(), "A site changed. Preserve the frozen panel.")
    groups = {}
    for site, batch in sites.items():
        rows = pages["panel"][site]["rows"]
        groups[site] = [(q, [a, batch[rows[i]["alternative"]][1]]) for i, (q,a) in enumerate(batch)]
    return groups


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
            decisions = [list(challenge(q, lines[j], lines[1-j], values[j], values[1-j])) for j in (0,1)]
            data[name].append(dict(scores=values, challenge=decisions))
    return data


def grade(values):
    from collections import Counter
    labels = json.loads(KEY.read_bytes())["pairs"]
    require(values.keys() == labels.keys() == SITES.keys(), "Different operators")
    total = Counter()
    groups, issues = {}, {}
    for site, rows in values.items():
        counts = Counter()
        require(len(rows) == panel.SIZE, "Incomplete operator")
        for pos, (row, code) in enumerate(zip(rows,labels[site],strict=True), 1):
            require(len(row["scores"]) == len(row["challenge"]) == 2, "Two directions required")
            for score, flags in zip(row["scores"], row["challenge"], strict=True):
                pair(score)
                require(len(flags) == 2 and all(type(f) is bool for f in flags), "Invalid flags")
                counts.update(all_old=int(flags[0]), all_new=int(flags[1]))
            if code != "DI":
                counts.update(excluded=1)
                continue
            (before_false, after_false), (before, after) = row["challenge"]
            counts.update(n=1, old_hits=int(before), hits=int(after), old_false=int(before_false), false=int(after_false),
                          gained=int(after and not before), lost=int(before and not after),
                          added_false=int(after_false and not before_false), avoided_false=int(before_false and not after_false))
            if after_false or not after:
                issues[site+"-"+str(pos)] = [k for k, v in (("false", after_false), ("miss", not after),
                                           ("lost", before and not after), ("new false", after_false and not before_false)) if v]
        groups[site] = counts
        total.update(counts)
    require(total["n"] == 42 and total["excluded"] == 18, "Changed subset")
    return groups, total, issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--local", type=Path)
    source.add_argument("--online", action="store_true", help="Read the four public follow-up sites")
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
            print("Rechecked 60 new questions and both directions")
    groups, totals, issues = grade(data)
    for k, counts in groups.items():
        print(k, dict(counts))
    print("New public questions", dict(totals))
    print("95% point target without a lost true challenge", previous.target(totals))
    print("One-based case numbers", json.dumps(issues))


if __name__ == "__main__":
    main()
