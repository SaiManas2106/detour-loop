"""Reconstruct and test the paired evidence experiment or recount the recorded decisions without network access."""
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
from tools.wording_panel import phrases, panel, require
from tools.independent_panel import near, words
from tools.coverage_history import archive, choose, domains, known_sites, last
from tools import fare_eval as main
from question_parts import scope, assess
from single_passage import inspect
from question_parts import combine
from answer_gap import compact
from tools import gap_eval as control
from tools.review_question import intent_view


PANEL = panel.DATA / "coverage-sources.json"
KEY = panel.DATA / "coverage-key.json"
RECORD = panel.DATA / "coverage-scores.json"
SITES = {
    "roar": "https://roaringcamp.com/FAQ",
    "ryde": "https://rydenfly.com.au/faq/",
    "gulf": "https://semgulf.com/faq/",
    "conx": "https://www.con-x-ion.com/faqs",
    "marine": "https://www.marineatlantic.ca/sailing-information/travel-information/frequently-asked-questions",
    "redy": "https://redy2go.com.au/faqs",
    "lake": "https://www.lake-express.com/plan-your-trip/travel-faqs/",
    "mn": "https://trainride.org/FAQ/",
    "granite": "https://gsscenic.com/frequently-asked-questions/",
    "arnold": "https://www.arnoldtransitcompany.com/about-us/faq/"
}
HEADERS = {
    "roar": (r'<strong>([^<>]+\?\s*)</strong>', None),
    "ryde": (r'<strong>(Q[:;][^<>]+)</strong>', None),
    "gulf": (r'<span>([^<>]+\?)</span></a></div>', r'<div class="faq-answer"[^>]*>'),
    "conx": (r'<a\b[^>]*aria-controls="myCollapseTab[^>]*>(.*?)</a>', r'<div[^>]*role="tabpanel"[^>]*>'),
    "marine": (r'<h3 class="h5">(.*?)</h3>', r'<div class="clearfix text-formatted field field--name-field-answer[^>]*>'),
    "redy": (r'<summary>(.*?)</summary>', r'<div\b[^>]*>'),
    "lake": (r'<span class="fusion-toggle-heading">(.*?)</span>', r'<div\b[^>]*class="panel-collapse[^>]*>'),
    "mn": (r'<button class="section-content-button"[^>]*>(.*?)</button>', r'<li hidden class="prose section-content[^>]*>'),
    "granite": (r'<a class="elementor-toggle-title"[^>]*>(.*?)</a>', r'<div id="elementor-tab-content-[^>]*>'),
    "arnold": (r'<span>([^<>]+\?)</span>', r'<div\b[^>]*h-accordion-item-content[^>]*>'),
}
PINS = {
    "question_parts.py": "816e0685de2744534658fad5d1cd6c2314e685b4f2d845c15932cd6b3cbbbc3e",
    "tools/coverage_history.py": "5788898b717b28ca14007c871cbbe81b99e5b119319a88586b67c2f9ed384ba7",
    "topic_similarity.py": "303ecb16083f864fbca2ecb0fe406a5d5efea3e92ef14b3537cd79d3bbe128d2",
    "tools/get_topics.py": "a35ff511cd8e4a67d30c6995d8508c7b5fa4752435f16f94abb0a456447d8fa3",
    "tests/test_question_parts.py": "3f33afc3406459ff43764c8012caeb2cb909eda89076b54398d9764031d65c5b",
    "docs/coverage-plan.md": "60d4e108f1c2b4b33524e77feb4a1d98e3d21118335d37d98bd688633c80c05c",
    "data/coverage-key.json": "e311994128449b0e6430554d510d13c91480a0b78e386c9f3e4d619b70e69c96",
    "data/coverage-sources.json": "340e3ee25ee869fc31a6f1b37a0c8ebeaa7ebd63191ea6d3da07cbf6daf5ac6f",
    "tools/single_eval.py": "eb924ebbd5e7457238612e58b33774283eb48ac973424a1abe6f7f6fcc6df05a"
}
CONTEXTS = last.CONTEXTS


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq96-"+site+".html")).read_bytes()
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
        q = re.sub(r"^(?:\d+[.)]|Q[:;.])\s+", "", q)
        if "?" not in q:
            continue
        chunk = text[head.end():heads[ix+1].start() if ix+1 < len(heads) else None]
        if content is None:
            if ix+1 == len(heads):
                require("</div>" in chunk or "</details>" in chunk, "Missing end of FAQ")
            chunk = re.split(r"</div>|</details>|<h2\b", chunk, maxsplit=1)[0]
            yield ix+1, q.replace("\u200b", "").strip(), re.sub(r"^A[:.;]\s+", "", panel.older.plain(chunk).replace("\u200b", "").strip())
            continue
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


def locked():
    main.pinned(PINS)
    last.locked()
    pages = main.validate(json.loads(PANEL.read_bytes()), SITES, set())
    key = json.loads(KEY.read_bytes())
    require(len(SITES) == 10, "Study changed")
    require(len(domains(SITES)) == 10 and not known_sites() & domains(SITES), "Repeated website")
    require([u for u, k in pages["search"] if k in SITES] == list(SITES.values()), "Source order changed")
    for site, batch in pages["panel"].items():
        n = len(batch["rows"])
        require(5 <= n <= 10 and batch["counts"]["focus"] >= 2, "Wrong coverage")
        require(n == len(key["triples"][site]), "Bad key")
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
    seen = archive(folder) if folder else None
    batches, used, bags = {}, set(), []
    for site, batch in pages["panel"].items():
        if seen:
            current, rows, accepted = choose(extract(site, fetch(site, folder)), seen)
            require(accepted and current == batch, "Selection changed at "+site)
        else:
            rows = restore(site, batch, None)
        for q, _ in rows:
            require(phrases(q) and not phrases(q) & used and not near(words(q), bags),
                    "Repeated question wording at "+site)
            used.update(phrases(q))
            bags.append(words(q))
        batches[site] = rows
    return batches


def pairs(batch):
    result = []
    for i in range(0, len(batch)-1, 2):
        qs = [batch[j][0] for j in (i, i+1)]
        if any(scope(q).parts or not q.endswith("?") or q.count("?") != 1 for q in qs):
            continue
        result.append((i, i+1))
        if len(result) == 3:
            break
    return result


class Cpu:
    def __init__(self, folder):
        from semantic_review import Verifier
        from answerability import Reader
        from passage_judge import Judge
        from topic_similarity import Topics
        self.model, self.reader = Verifier.open(folder), Reader(folder)
        self.judge, self.topics = Judge(folder), Topics(folder)

    def __call__(self, q, lines):
        return (self.model.scores(q, lines), {k: self.reader(q, t) for k, t in lines.items()},
                {k: self.judge(q, t) for k, t in lines.items()}, self.topics.scores(q, lines))


def numbers(q, texts, cpu):
    values = cpu(q, dict(enumerate(texts)))
    return {name: [list(v[j]) if i == 0 else v[j] for j in range(len(texts))]
            for i, (name, v) in enumerate(zip(FIELDS, values, strict=True))}


FIELDS = ("scores", "margins", "checks", "topics")


def mapping(ids):
    return {chr(97+i): j for i, j in enumerate(ids)}


def select_values(row, keys):
    return tuple({k: row[field][j] for k, j in keys.items()} for field in FIELDS)


def scenario(q, texts, row, ids):
    def run(keys):
        lines = {k: texts[j] for k, j in keys.items()}
        s, spans, direct, dense = select_values(row, keys)
        base = inspect(q, lines, s, spans, direct)[0]
        new = assess(q, lines, s, spans, direct, dense)
        methods = [base, compact(q, lines, s, spans), new]
        values = [[keys.get(d.line), d.status, d.basis] for d in methods]
        if ids == CONTEXTS["pair"]:
            flags = {j: intent_view(q, lines, [k], s, coverage=True)[0].paired for k, j in keys.items()}
            values.append([flags[j] for j in ids])
        return values
    result = run(mapping(ids))
    require(result == run(mapping(reversed(ids))), "Primary order dependence")
    return result


COMBINATIONS = ((0, 1), (0,), (1,))


def joined(qs, texts, rows, ids):
    question = " ".join(qs)
    recognized = scope(question).parts == tuple(qs)
    fields = dict(zip([question, *qs], rows, strict=True))

    def run(keys):
        lines = {k: texts[j] for k, j in keys.items()}
        def read(q, current):
            require(lines == current, "A removed passage returned")
            return select_values(fields[q], keys)
        old = inspect(question, lines, *read(question, lines)[:3])[0]
        view = combine(question, lines, read)
        parts = [keys.get(item["suggestion"]) for item in view["parts"]] if recognized else [None, None]
        return [[keys.get(old.line)]*2, [keys.get(view["whole"]["suggestion"])]*2, parts]

    result = run(mapping(ids))
    require(result == run(mapping(reversed(ids))), "Compound order dependence")
    return result


def calculate(groups, cpu=None, saved=None):
    results, extra = {}, {}
    for site, batch in groups.items():
        results[site], extra[site] = [], []
        for i, (q, texts) in enumerate(batch):
            source = numbers(q, texts, cpu) if cpu else saved["primary"][site][i]
            row = {f: source[f] for f in FIELDS}
            for c, ids in CONTEXTS.items():
                row[c] = scenario(q, texts, row, ids)
            row["parts"] = len(scope(q).parts)
            row["natural"] = []
            for idx, part in enumerate(scope(q).parts):
                part_scores = numbers(part, texts, cpu) if cpu else source["natural"][idx]
                probe = {f: part_scores[f] for f in FIELDS}
                probe["pair"] = scenario(part, texts, probe, CONTEXTS["pair"])
                row["natural"].append(probe)
            results[site].append(row)
        for i, pair in enumerate(pairs(batch)):
            qs = [batch[j][0] for j in pair]
            texts = [batch[j][1][0] for j in pair]
            rows = ([numbers(q, texts, cpu) for q in [" ".join(qs), *qs]] if cpu
                    else saved["joint"][site][i]["rows"])
            require(len(set(texts)) == 2, "Repeated text")
            extra[site].append(dict(pair=list(pair), rows=rows, recognized=scope(" ".join(qs)).parts == tuple(qs),
                              results=[joined(qs, texts, rows, ids) for ids in COMBINATIONS]))
        if cpu:
            print(site, "completed", len(batch), "questions", len(extra[site]), "pairs", flush=True)
    return dict(primary=results, joint=extra)


def joined_metrics(records, key):
    groups = {c: {m: Counter() for m in ("old", "whole", "parts")} for c in ("both", "withdrawn")}
    for site, batch in records["joint"].items():
        for item, cross in zip(batch, key["cross"][site], strict=True):
            i, j = item["pair"]
            labels = [key["triples"][site][i][0]+cross[0], cross[1]+key["triples"][site][j][0]]
            for ids, outputs in zip(COMBINATIONS, item["results"], strict=True):
                group = groups["both" if len(ids) == 2 else "withdrawn"]
                for stats, suggestions in zip(group.values(), outputs, strict=True):
                    complete = covered = True
                    for pair, choice in zip(labels, suggestions, strict=True):
                        require(choice in (*ids, None), "Citation no longer present")
                        good = choice is not None and pair[choice] == "D"
                        available = any(pair[a] == "D" for a in ids)
                        gap = all(pair[a] == "I" for a in ids)
                        covered &= good
                        complete &= available
                        stats.update(total=1, useful=int(good), available=int(available), gap=int(gap),
                                     proposed=int(choice is not None), unresolved=int(choice is None and gap))
                    stats.update(complete=int(complete), covered=int(covered))
    return groups


def grade(records, pages, key, omit=None):
    raw, _ = control.grade(records["primary"], pages, key, omit)
    return {c: {"prior": r["prior"], "single": r["judge"]} for c, r in raw.items()}


def report(records, pages, key):
    results = grade(records, pages, key)
    for c, methods in results.items():
        for method, t in methods.items():
            print(c, method, last.metrics(t), "lost requests", t["lost_requests"])
    print("Release conditions", last.decision(results))
    for c, methods in joined_metrics(records, key).items():
        for method, r in methods.items():
            print(c, method, dict(r))
    for site in SITES:
        print("Without", site, last.metrics(grade(records, pages, key, site)["stress"]["single"]))
        for i, row in enumerate(records["primary"][site], 1):
            if row["parts"]:
                print("Natural split", site, i, row["parts"], row["pair"][2][:2],
                      [a["pair"][2][:2] for a in row["natural"]])
            for c in CONTEXTS:
                if row[c][0][:2] != row[c][2][:2]:
                    print("Changed", site, i, c, key["triples"][site][i-1], row[c][0], row[c][2])


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--local", type=Path)
    source.add_argument("--online", action="store_true")
    parser.add_argument("--models", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    require(not args.record or args.local and args.models and not RECORD.exists(), "Keep the original record")
    require(not args.models or args.local or args.online, "Models need original texts")
    pages, key = locked()
    values = None if args.record else json.loads(RECORD.read_bytes())
    if args.online or args.local:
        groups = select(pages, args.local)
        data = calculate(groups, Cpu(args.models) if args.models else None, values)
        if args.record:
            values = data
        else:
            for site in SITES:
                for a, b in zip(data["primary"][site], values["primary"][site], strict=True):
                    require(all(a[k] == b[k] for k in (*CONTEXTS, "parts")), "Decision drift")
                    require([p["pair"] for p in a["natural"]] == [p["pair"] for p in b["natural"]], "Part drift")
                for a, b in zip(data["joint"][site], values["joint"][site], strict=True):
                    require(all(a[k] == b[k] for k in ("pair", "recognized", "results")), "Split drift")
            print("Replayed selected questions and withdrawals in both orders")
    report(values, pages, key)
    if args.record:
        with RECORD.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(values, out, indent=1)
            out.write("\n")


if __name__ == "__main__":
    run()
