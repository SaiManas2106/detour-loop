"""Reconstruct and test the single passage comparison or recount the recorded decisions without network access."""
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
from tools.wording_panel import phrases, panel, require
from tools.independent_panel import near, words
from tools.policy_history import archive, choose, domains, known_sites, last
from tools import fare_eval as main
from policy_evidence import supplement
from tools.single_eval import metrics, meets


PANEL = panel.DATA / "policy-sources.json"
KEY = panel.DATA / "policy-key.json"
RECORD = panel.DATA / "policy-scores.json"
SITES = {
    "guelph": "https://guelph.ca/living/getting-around/bus/faqs/",
    "irish": "https://www.irishferries.com/uk-en/frequently-asked-questions/ireland-uk-routes/",
    "sind": "https://www.sindbad.pl/en/contact-and-help/faq",
    "reg": "https://www.regina.ca/transportation-roads-parking/transit/coming-soon-new-transit-fare-system",
    "family": "https://familyoutings.co.uk/faqs",
    "dieppe": "https://www.dieppe.ca/en/vivre-ici/transports/transport-a-la-demande/frequently-asked-questions-on-demand-transit/"
}
HEADERS = {
    "guelph": (r'<h2 class="wp-block-heading"[^>]*>(.*?)</h2>', None),
    "irish": (r'<div class="accordion-header div-header-count[^>]*>(.*?)</div>', r'<div class="accordion-content div-content-count[^>]*>'),
    "sind": (r'<div class="question">(.*?)</div>', r'<div class="answer">'),
    "reg": (r'<strong>(Q:.*?)</strong>', r'<blockquote>'),
    "family": (r'<h3>(.*?)</h3>', r'<div class="panel">'),
    "dieppe": (r'<a\b[^>]*role="button"[^>]*>(.*?)</a>', r'<div id="collapse_[^>]*>'),
}
PINS = {
    "policy_evidence.py": "04cb287b586621d2302c0d98baab90f93634e82fd089147baddf9b17bce62b35",
    "tools/policy_history.py": "c6f33fec16c0979850bbceb25d854b669e4bfdc8663366f8ff23f9062891ab77",
    "docs/policy-plan.md": "13a8dbc6621691fff6fadc4df1cdfb816eacf3c7ba5cf49543406ec1d1201c8d",
    "tools/coverage_eval.py": "3238029914161ca50cfcb5e1f278488377834aa60afa40eedc1519be44e2d9e4",
    "data/policy-sources.json": "8da255b88f6bbeb67b757f656cebcde17713758e658e69a7b3ab4f349714427f",
    "data/policy-key.json": "f79fabedda51330b99c8daed3c8afe18ac1c71e0eac0b06ffd1dd8b635909150"
}
CONTEXTS = last.CONTEXTS


def fetch(site, folder):
    if folder is not None:
        return (Path(folder)/("faq97-"+site+".html")).read_bytes()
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
    require(len(SITES) == 6, "Study changed")
    require(len(domains(SITES)) == 6 and not known_sites() & domains(SITES), "Repeated website")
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



def calculate(groups, cpu=None, saved=None):
    records = {}
    for site, batch in groups.items():
        records[site] = []
        for i, (q, texts) in enumerate(batch):
            source = last.numbers(q, texts, cpu) if cpu else saved[site][i]
            row = {f: source[f] for f in last.FIELDS}
            for c, ids in CONTEXTS.items():
                reference = last.scenario(q, texts, row, ids)
                decisions = []
                for order in (ids, reversed(ids)):
                    keys = last.mapping(order)
                    lines = {k: texts[j] for k, j in keys.items()}
                    choice = supplement(q, lines, *last.select_values(row, keys))
                    decisions.append([keys.get(choice.line), choice.status, choice.basis])
                require(decisions[0] == decisions[1], "Different ID order")
                require(reference[0][1] == "abstain" or reference[0] == decisions[0], "Changed prior decision")
                row[c] = [reference[0], reference[2], decisions[0], *reference[3:]]
            records[site].append(row)
        if cpu:
            print(site, "completed", len(batch), flush=True)
    return records


def report(records, pages, key):
    groups, _ = last.control.grade(records, pages, key)
    for c, methods in groups.items():
        for name, row in zip(("prior", "first", "additive"), methods.values(), strict=True):
            print(c, name, metrics(row))
    t = groups["stress"]["judge"]
    print("Release conditions", {
        "suggestion precision": meets(t["D"], sum(t[k] for k in "DIU")),
        "request precision": meets(t["correct"], t["ask"]),
        "all successes kept": all(not (v["judge"]["lost"] or v["judge"]["lost_requests"]) for v in groups.values()),
        "additional indirect": t["found"] > groups["stress"]["prior"]["found"]})
    for site, batch in records.items():
        g, _ = last.control.grade(records, pages, key, omit=site)
        print("Without", site, metrics(g["stress"]["judge"]))
        for i, row in enumerate(batch, 1):
            for c in CONTEXTS:
                if row[c][0] != row[c][2]:
                    print("Added", site, i, c, key["triples"][site][i-1], row[c][2])


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--local", type=Path)
    source.add_argument("--online", action="store_true", help="Reconstruct from public FAQ pages")
    parser.add_argument("--models", type=Path, help="Local CPU model folder")
    parser.add_argument("--record", action="store_true", help="Write only if no record exists")
    args = parser.parse_args()
    pages, key = locked()
    require(not args.models or args.local or args.online, "Models need original texts")
    require(not args.record or args.models and args.local and not RECORD.exists(), "Keep the original record")
    values = None if args.record else json.loads(RECORD.read_bytes())
    if args.online or args.local:
        inputs = select(pages, args.local)
        current = calculate(inputs, last.Cpu(args.models) if args.models else None, values)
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
