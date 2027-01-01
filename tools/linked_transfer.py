"""Audit the order of every passage independently of the decision to suggest one."""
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
from linked_review import LocalScores, canonical, requests, digest
from reading_list import ordered
from tools import linked_eval as trial, linked_panel as first
from tools.linked_panel import panel, DATA, require
from tools.fare_eval import pinned

SOURCES = DATA / "linked-transfer.json"
SCORES = DATA / "linked-transfer-scores.json"
RESULT = DATA / "linked-transfer-decisions.json"
PINS = {
    "data/linked-transfer.json": "6085f7ba6ad37cb7f081863afe24451f9a2acdf489fb69495a29ec50f397283d",
    "docs/linked-transfer-plan.md": "985817e43c8e8fb6c12bc1afb3577ac83dd7bb3cb3fe6c358f4dd623a4a3b2b1",
    "tools/linked_panel.py": "fde9ecfa1d391cbdcfe123ab8ab39139e2b41587b95c99fcd9fc7c008145bece",
    "tools/linked_eval.py": "c925a6c29c54e0d6174c579f7ef5700ec4b71e3d82009737cf47461f0999e3de",
    "reading_list.py": "be26d1e5588cb3d20d9a0e722dfd9fdaf89c028ce01edcf6d3e94adb884a7bd7"
}
HEADERS = {
    "crown": (r'<div class="vc_toggle_title"><div>(.*?)</div>', r'<div class="vc_toggle_content">'),
    "ferry": (r'<div class="e-n-accordion-item-title-text">(.*?)</div>', r'<div [^>]*role="region"[^>]*>'),
    "oasis": (r'<button class="accordion black">(.*?)</button>', r'<div class="panel black">'),
}


def fetch(site, folder, sites):
    if folder is not None:
        return (Path(folder)/("faq110-"+site+".html")).read_bytes()
    request = urllib.request.Request(sites[site], headers={"User-Agent": "DetourLoop/1.0 (public FAQ research)"})
    with urllib.request.urlopen(request, timeout=40) as response:
        require(response.geturl() == sites[site] and response.headers.get_content_type() == "text/html", "Unexpected page")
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
        q = re.sub(r"^(?:\d+[.)]|Q[:;.])\s+", "", q)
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
                yield ix+1, q, re.sub(r"^A[:.]\s+", "", reply)
                break
        require(depth == 0, "Unclosed content at "+site)


def recover(data, folder):
    selected = {}
    require(data["sites"].keys() == HEADERS.keys(), "Unexpected source list")
    for site, batch in data["panel"].items():
        rows = {i: (q, a) for i, q, a in extract(site, fetch(site, folder, data["sites"]))}
        selected[site] = []
        for r in batch["rows"]:
            q = rows[r["position"]][0]
            texts = [rows[r[col]][1] for col in ("position", "rival_position", "another_position")]
            require([panel.digest(s) for s in (q, *texts)] == [r[k] for k in ("q", "a", "rival", "another")],
                    "Source drift at "+site)
            selected[site].append((q, texts))
    return inputs(data, selected)


def inputs(data, selected):
    result = {}
    require(set(data["questions"]) == set(selected) and len(selected) == 3, "Missing website")
    for site, rows in data["questions"].items():
        require(len(rows) == 4, "Missing case")
        for i, (q, refs, grades, indirect) in enumerate(rows, 1):
            texts = [selected[site][j-1][1][0] for j in refs]
            require(len(requests(q)) == len(grades) == 2 and len(set(texts)) == len(texts) == 3
                    and all(g.count("D") == (n == 1 or i != 4) and len(g) == 3 and set(g) <= {"D","I"}
                            for n, g in enumerate(grades, 1)), "Changed transfer question")
            result[f"{site}.{i}"] = q, texts
    return result


def score(pairs, models):
    reader = LocalScores(models)
    scores = {}
    for k, (q, ts) in pairs.items():
        scores[k] = []
        for req in requests(q):
            forms = dict.fromkeys((req.original, canonical(req.original), req.variant))
            scores[k].append(dict(input=digest([req.original, ts]),
                                  forms=[dict(query=digest(x), raw=reader(x, ts)) for x in forms]))
        print("Scored", k, flush=True)
    return scores


def audit_order(req, texts, row):
    outcomes = trial.evaluate(req, texts, row)
    queries = (req.original, canonical(req.original), req.variant)
    raw = dict(zip(dict.fromkeys(queries), (f["raw"] for f in row["forms"]), strict=True))
    lines = dict(enumerate(texts))
    reverse = dict(reversed(list(lines.items())))
    orders = [ordered(q, lines, raw[q]) for q in queries]
    for q, order in zip(queries, orders, strict=True):
        numbers = {k: list(reversed(v)) for k, v in raw[q].items()}
        require(ordered(q, reverse, numbers) == order, "Order sensitive to reversal")
    return dict(order=orders, picks=outcomes["three"]["picks"])


def calculate(batch, signals):
    require(batch.keys() == signals.keys(), "Missing scores")
    return {k: [audit_order(req, ts, row) for req, row in zip(requests(q), signals[k], strict=True)]
            for k, (q, ts) in batch.items()}


def summarize(data, gold, omit=None):
    counts = [Counter() for _ in trial.METHODS]
    require(data.keys() == gold.keys(), "Missing pairs")
    for k, grades in gold.items():
        if k.split(".")[0] == omit:
            continue
        completed = [True]*len(counts)
        for out, grade in zip(data[k], grades, strict=True):
            metrics = trial.count(out, grade, {0, 1, 2})
            require(all(sorted(order) == [0, 1, 2] for order in out["order"]), "Not a permutation")
            labels, implied = grade
            hit = [labels[order[0]] == "D" for order in out["order"]]
            for j, (total, fact, correct) in enumerate(zip(counts, metrics, hit, strict=True)):
                total.update(fact)
                total.update(first=int(correct), indirect_first=int(out["order"][j][0] in implied),
                             first_gain=int(correct and not hit[0]), first_loss=int(not correct and hit[0]))
                completed[j] &= correct
        for total, success in zip(counts, completed, strict=True):
            total.update(both=int(success))
    return counts


def grade_map(data):
    return {f"{s}.{i}": [(g, {g.index("D")} if n in indirect else set()) for n, g in enumerate(grades, 1)]
            for s, group in data["questions"].items() for i, (_, _, grades, indirect) in enumerate(group, 1)}


def sensitivity():
    """A verified annotation error. Report both counts, never overwrite the locked key."""
    data = json.loads(SOURCES.read_bytes())
    gold = grade_map(data)
    require(gold["crown.4"][1] == ("III", set()), "Unexpected original surcharge key")
    gold["crown.4"][1] = ("DII", set())
    return summarize(json.loads(RESULT.read_bytes()), gold)


def run(folder=None, online=False, models=None, record=False):
    pinned(PINS)
    data = json.loads(SOURCES.read_bytes())
    if not record:
        saved = json.loads(RESULT.read_bytes())
    if folder or online:
        batch = recover(data, folder)
        require(re.search(r"\b2% surcharge\b", batch["crown.4"][1][0], re.I),
                "Check the separate surcharge correction against source")
        scores = score(batch, models) if models else json.loads(SCORES.read_bytes())
        current = calculate(batch, scores)
        if record:
            require(folder and not models, "Local capture only")
            saved = current
            with RESULT.open("x", encoding="utf-8", newline="\n") as out:
                out.write(json.dumps(saved, indent=2)+"\n")
        else:
            require(saved == current, "Different decisions")
    gold = grade_map(data)
    return summarize(saved, gold), {s: summarize(saved, gold, s) for s in HEADERS}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--online", action="store_true")
    source.add_argument("--folder", type=Path)
    parser.add_argument("--models", type=Path)
    args = parser.parse_args()
    if args.models and not (args.folder or args.online):
        parser.error("Choose a text source when rerunning models")
    totals, omitted = run(args.folder, args.online, args.models)
    print("Frozen key, including the mistaken surcharge gap")
    for name, result in zip(trial.METHODS, totals):
        print(name, "{valid}/{shown} suggestions valid, {valid}/{answerable} found, "
              "{unsupported}/{gaps} gap errors, {first}/{answerable} ranked first when answerable, "
              "{first_gain} gains and {first_loss} losses, {both}/9 complete first ranks".format(**result))
    for site, rows in omitted.items():
        print("Without", site, [r["first"] for r in rows], "out of", rows[-1]["answerable"])
    print("Separate post-scoring correction for Crown Coaches card surcharge")
    for name, result in zip(trial.METHODS, sensitivity()):
        print(name, "{valid}/{shown} suggestions valid, {valid}/{answerable} found, "
              "{unsupported}/{gaps} gap errors, {first}/{answerable} first when answerable".format(**result))
