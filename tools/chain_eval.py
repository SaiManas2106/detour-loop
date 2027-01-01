"""Reconstruct and test the citation continuity check or recount the recorded decisions without network access."""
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
from tools.chain_history import archive, choose, domains, known_sites, last
from tools import fare_eval as main
from question_parts import assess
from single_passage import inspect

from evidence_chain import trace, recognize, separate
from tools import coverage_eval as base
from tools.coverage_eval import COMBINATIONS, select_values, mapping, Cpu


PANEL = panel.DATA / "chain-sources.json"
KEY = panel.DATA / "chain-key.json"
RECORD = panel.DATA / "chain-scores.json"
SITES = {
    "camp": "https://campbellriverwhalewatching.com/about-us/faq/",
    "abc": "https://www.abcshuttle.com/faq/",
    "scbt": "https://www.scbt.org.uk/frequently-asked-questions-faq/",
    "rrx": "https://www.rrxshuttles.com/faq",
    "thames": "https://thamesriversightseeing.com/faqs/",
    "big": "https://biganimalencounters.com/faq/",
    "stu": "https://www.stuartlinecruises.co.uk/faqs/",
    "vww": "https://vancouverwhalewatch.com/frequently-asked-questions/"
}
HEADERS = {
    "camp": (r'<summary>(.*?)</summary>', None),
    "abc": (r'<h4>(.*?)</h4>', r'<div class="vc_toggle_content">'),
    "scbt": (r'<h3 class="et_pb_toggle_title">(.*?)</h3>', r'<div class="et_pb_toggle_content[^>]*>'),
    "rrx": (r'<div class="question-text">(.*?)</div>', r'<div class="answer[^>]*>'),
    "thames": (r'<div class="jet-toggle__label-text">(.*?)</div>', r'<div id="jet-toggle-content-[^>]*>'),
    "big": (r'<a class="elementor-toggle-title"[^>]*>(.*?)</a>', r'<div id="elementor-tab-content-[^>]*>'),
    "stu": (r'<a class="fl-accordion-button-label"[^>]*>(.*?)</a>', r'<div id="fl-accordion[^>]*>'),
    "vww": (r'<span class="fusion-toggle-heading">(.*?)</span>', r'<div\b[^>]*class="panel-collapse[^>]*>'),
}
PINS = {
    "evidence_chain.py": "69332fd037adb9d4ff8c71f4c43fdcc1e3f4fdb8b09e13a4efb3c68fdaa75043",
    "tools/chain_history.py": "8f44e90ece7d042266e21f5786fcbb2ec41efd1be38459331cd91e33edae6285",
    "tests/test_evidence_chain.py": "8c49b11611c23d7f54a28391b16355575f15b48a8d2fb7bd6770feb4352a2623",
    "docs/chain-plan.md": "b73d971b102a21125646b6ca60a8220f846ffaf7af08dc77776b038c0fb8211b",
    "data/chain-sources.json": "42bb58b2e178afb2bfeac5a142b765921ba382789f703de74ad5e478c769e46c",
    "data/chain-key.json": "bb357e47b1047a8dcdde5c3575e1e95d248e1a292604cefb7e9abfec697cfb21",
    "tools/coverage_eval.py": "3238029914161ca50cfcb5e1f278488377834aa60afa40eedc1519be44e2d9e4",
    "tools/policy_eval.py": "6935d18ef849f265f5171a226c62748df8a4dcd327d5f21243076a1a536e26ee"
}
CONTEXTS = base.CONTEXTS


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq98-"+site+".html")).read_bytes()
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
    require(len(SITES) == 8, "Study changed")
    require(len(domains(SITES)) == 8 and not known_sites() & domains(SITES), "Repeated website")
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


def standalone(q, texts, row, ids):
    def run(keys):
        lines = {k: texts[j] for k, j in keys.items()}
        signals = select_values(row, keys)
        methods = [assess(q, lines, *signals), inspect(q, lines, *signals[:3])[0],
                   recognize(q, lines, *signals)]
        return [[keys.get(d.line), d.status, d.basis] for d in methods]

    result = run(mapping(ids))
    require(result == run(mapping(reversed(ids))), "Primary order dependence")
    return result


def compare(qs, texts, item):
    def run(keys):
        lines = {k: texts[j] for k, j in keys.items()}

        def read(text, current):
            require(lines == current, "Expected starting lines")
            return select_values(item["rows"][1+qs.index(text)], keys)

        outputs, details = [], []
        for ids, original in zip(COMBINATIONS, item["results"], strict=True):
            removed = next((k for k, j in keys.items() if j not in ids), None)
            state = trace(" ".join(qs), lines, read, removed)
            view = state["current" if removed is None else "after"]
            outputs.append([original[0], original[2], [keys.get(k) for k in view["suggestions"]]])
            details.append({field: view[field] for field in ("unresolved", "retained", "requests")})
        return outputs, details

    results = run(mapping((0, 1)))
    require(results == run(mapping((1, 0))), "Compound order dependence")
    return results


def calculate(groups, cpu=None, saved=None):
    data = base.calculate(groups, cpu, saved)
    for site, batch in groups.items():
        for (q, texts), row in zip(batch, data["primary"][site], strict=True):
            for c, ids in CONTEXTS.items():
                row[c][:3] = standalone(q, texts, row, ids)
            row["parts"] = len(separate(q).parts)
        for item in data["joint"][site]:
            qs = [batch[j][0] for j in item["pair"]]
            texts = [batch[j][1][0] for j in item["pair"]]
            item["results"], item["details"] = compare(qs, texts, item)
    return data


def combined(records, key):
    groups = base.joined_metrics(records, key)
    for site, batch in records["joint"].items():
        for item, cross in zip(batch, key["cross"][site], strict=True):
            i, j = item["pair"]
            labels = [key["triples"][site][i][0]+cross[0], cross[1]+key["triples"][site][j][0]]
            for ids, outputs, detail in zip(COMBINATIONS, item["results"], item["details"], strict=True):
                stats = groups["both" if len(ids) == 2 else "withdrawn"]["parts"]
                missing = [k for k, choice in enumerate(outputs[2], 1) if choice is None]
                require(missing == detail["unresolved"], "Incorrect gap list")
                for k, (pair, old, new) in enumerate(zip(labels, *outputs[1:], strict=True), 1):
                    was_good = old is not None and pair[old] == "D"
                    good = new is not None and pair[new] == "D"
                    held = k in detail["retained"]
                    if held:
                        require(len(ids) == 1 and new is not None and new == item["results"][0][2][k-1],
                                "Bad retained citation")
                    stats.update(lost=int(was_good and not good), added=int(good and not was_good),
                                 carried=int(held), carried_good=int(held and good))
    return groups


def report(records, pages, key):
    results = base.grade(records, pages, key)
    for c, methods in results.items():
        for method, t in methods.items():
            print(c, method, base.last.metrics(t), "lost requests", t["lost_requests"])
    print("Release conditions", base.last.decision(results))
    for c, methods in combined(records, key).items():
        for method in ("whole", "parts"):
            print(c, "previous" if method == "whole" else "new", dict(methods[method]))
        r = methods["parts"]
        print("Parts pass", bool(r["proposed"] and 100*r["useful"] >= 95*r["proposed"] and not r["lost"]))
    for site in SITES:
        print("Without", site, base.last.metrics(base.grade(records, pages, key, site)["stress"]["single"]))
        for i, row in enumerate(records["primary"][site], 1):
            if row["parts"]:
                print("Natural split", site, i, row["parts"], row["pair"][2][:2])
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
                for a, b in zip(data["joint"][site], values["joint"][site], strict=True):
                    require(a["pair"] == b["pair"] and a["results"] == b["results"]
                            and a["details"] == b["details"], "Split drift")
            print("Replayed selected questions and withdrawals in both orders")
    report(values, pages, key)
    if args.record:
        with RECORD.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{"+",\n".join(json.dumps(field)+":{\n"+",\n".join(
                json.dumps(site)+":[\n"+",\n".join(json.dumps(item, separators=(",", ":"))
                    for item in batch)+"\n]" for site, batch in block.items())+"\n}"
                    for field, block in values.items())+"}")
            out.write("\n")


if __name__ == "__main__":
    run()
