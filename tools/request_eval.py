"""Reproduce the six-source paired study. Selection and labels stay outside the decision function."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from request_review import challenge
from semantic_review import Verifier, pair
from tools import condition_retest as previous

panel = previous.panel
require = panel.require
PANEL = panel.DATA / "request-panel.json"
RECORD = panel.DATA / "request-scores.json"
KEY = panel.DATA / "request-key.json"
SITES = {
    "cota": "https://cota.com/contact/faq/",
    "first": "https://www.firstbus.co.uk/york/tickets/ways-pay-faqs",
    "bahamas": "https://bahamasferries.com/faq/",
    "catalina": "https://catalinaexpress.com/faq/",
    "ricoferry": "https://www.puertoricoferry.com/faq-english/",
    "shepler": "https://www.sheplersferry.com/travel-faqs/"
}
BUTTON = (r'<button class="accordion-button[^>]*>(.*?)</button>', r'<div class="accordion-body[^"]*">')
MARKUP = {
    "first": BUTTON, "bahamas": BUTTON,
    "cota": (r"<summary>(.*?)</summary>", r"<div>"),
    "ricoferry": (r"<h4>(.*?)</h4>", r'<div class="vc_toggle_content">'),
    "shepler": (r'<h5 class="et_pb_toggle_title">(.*?)</h5>', r'<div class="et_pb_toggle_content[^"]*">'),
    "catalina": (r"<p><strong>([^<>]+?\?)</strong></p>", None),
}
EXTRA = re.compile(r"\b(?:why|how come|reasons?|purpose|costs?|fares?|prices?|charges?|fees?|how much|"
                   r"need|needed|require|required|requirements?|must|have to|documents?|proof)\b", re.I)
TOPICS = {"R": "reason", "Q": "requirements", "C": "cost", "M": "mixed", "O": "other"}


def earlier():
    known = previous.earlier()
    known.update(row["normalized"] for v in previous.locked()["panel"].values() for row in v["rows"])
    require(len(known) == 882, "Changed earlier panels")
    return known


def load(site, folder):
    if folder is not None:
        return (Path(folder)/("faq82-"+site+".html")).read_bytes()
    request = urllib.request.Request(SITES[site], headers={"User-Agent": "DetourLoop/1.0 (public FAQ research)"})
    with urllib.request.urlopen(request, timeout=40) as response:
        require(response.geturl() == SITES[site] and response.headers.get_content_type() == "text/html", "Unexpected page")
        raw = response.read(2400000)
    require(len(raw) < 2400000, "Large page")
    return raw


def extract(site, raw):
    text = re.sub(r"<(script|style|svg)\b[^>]*>.*?</\1\s*>", "", raw.decode("utf-8-sig"), flags=re.I | re.S)
    title, content = MARKUP[site]
    heads = list(re.finditer(title, text, re.S))
    for ix, head in enumerate(heads):
        q = panel.older.plain(head[1])
        if "?" not in q:
            continue
        chunk = text[head.end():heads[ix+1].start() if ix+1 < len(heads) else None]
        if content is None:
            inside = chunk.partition('</li>')[0]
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
        "request_review.py": "41389610341620d26b1cdfef5371ab2c165cc0813170b9f2d9ceccc89b906985",
        "tools/condition_retest.py": "c479dfb02a940e2b882b0a277bff25d54811aa613e0499ba544fc3a5d4b6e5e7",
        "data/request-key.json": "16e2354c77f25c21b948db4ba45ae1d4d582a94a88cf4619aef3ae901d1c4ace",
        "data/request-panel.json": "9402b0f3aa30e379eae2fb33b52826e5434f5f1c71e8abbef2e1f361aaeab9bf",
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
    require(len(known) == 990, "Incorrect coverage")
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


def outcome(code, flags):
    require(code in ("DI", "ID"), "Need one direct and one incomplete")
    before, after = flags[code.index("I")]
    old_fp, fp = flags[code.index("D")]
    return Counter(n=1, old_hits=int(before), hits=int(after), old_false=int(old_fp), false=int(fp),
                   gained=int(after and not before), lost=int(before and not after),
                   added_false=int(fp and not old_fp), avoided_false=int(old_fp and not fp))


def grade(values):
    key = json.loads(KEY.read_bytes())
    require(values.keys() == key["pairs"].keys() == key["topics"].keys() == SITES.keys(), "Changed operators")
    totals, groups, issues = Counter(), {}, {}
    for site, batch in values.items():
        for i, (row, code, label) in enumerate(zip(batch, key["pairs"][site], key["topics"][site], strict=True)):
            require(len(code) == 2 and set(code) <= set("DIU") and label in TOPICS, "Invalid key")
            require(len(row["scores"]) == len(row["challenge"]) == 2, "Two directions required")
            for score, flags in zip(row["scores"], row["challenge"], strict=True):
                pair(score)
                require(len(flags) == 2 and all(type(f) is bool for f in flags), "Invalid flags")
            part = "initial" if i < panel.SIZE else "extra"
            delta = outcome(code, row["challenge"]) if sorted(code) == ["D", "I"] else Counter(excluded=1)
            totals.update(delta)
            for name in (site, part, TOPICS[label], "focused" if label != "O" else "unfocused"):
                groups.setdefault(name, Counter()).update(delta)
            problems = [k for k in ("false", "lost", "gained", "avoided_false", "added_false") if delta[k]]
            if delta["n"] and not delta["hits"]:
                problems.append("miss")
            if problems:
                issues[f"{site}-{i+1}"] = problems
    require(totals["n"] == 95 and totals["excluded"] == 13, "Changed primary subset")
    return groups, totals, issues


def rates(counts):
    def percent(n, d):
        return f"{100*n/d:.1f}%" if d else "undefined"
    def result(prefix):
        tp, fp = counts[prefix+"hits"], counts[prefix+"false"]
        return f"{tp} useful, {fp} false, P {percent(tp,tp+fp)}, R {percent(tp,counts['n'])}"
    return (f"{counts['n']} pairs, {counts['excluded']} excluded. {result('old_')} -> {result('')}. "
            f"{counts['lost']} lost, {counts['gained']} gained, {counts['added_false']} new false.")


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
            print("Rechecked 108 new questions and both directions")
    groups, totals, issues = grade(data)
    for k, counts in groups.items():
        print(k, rates(counts))
    print("New public questions", rates(totals))
    print("95% point target without a lost true challenge", previous.previous.target(totals))
    print("One-based case numbers", json.dumps(issues))


if __name__ == "__main__":
    main()
