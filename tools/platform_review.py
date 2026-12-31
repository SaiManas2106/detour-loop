"""Verify the frozen Japanese access restriction and separate HTML controls."""
from argparse import ArgumentParser
from hashlib import sha256
import html
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import aichi_review as previous

nv = previous.nv
LABELS = previous.LABELS.with_name("platform-labels.json")
READINGS = LABELS.with_name("platform-readings.json")
ALIASES = ("Echigo Tokimeki Railway", "Echigo TOKImeki Railway Company", "えちごトキめき鉄道",
           "えちごトキめき鉄道株式会社", "Ainokaze Toyama Railway", "Ainokaze Toyama Railway Company",
           "あいの風とやま鉄道株式会社", "あいの風とやま鉄道")


def locked():
    raw = LABELS.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != "b0ad275a88a26ea2bce23a449990cfda29473fe29d51d77fff90b0b3c0dea306":
        raise ValueError("Check labels against f0d8e46")
    return json.loads(raw)


def saved():
    raw = READINGS.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != "205ce58a6230839d6dd01660f52a1cdf83992146364ea4305d85d2bb03401ede":
        raise ValueError("Check original Japanese readings")
    return json.loads(raw)


def passage(key, page, keep_deleted=False):
    if key == "naoetsu":
        # Complete adjacent bullets on closure and assisted access, in order.
        start = page.index("・当日は11:30頃")
        end = "係員までお声かけ下さい。"
        return page[start:page.index(end, start) + len(end)].replace("<br />", "")
    if key not in ("toyama", "parking"):
        raise ValueError("Unknown format")
    article = page.split('<h2 class="title">', 1)[1].split("</article>", 1)[0]
    title = article.split("</h2>", 1)[0]
    text = article.split('<div class="postbody">', 1)[1]
    if text.count("<del>") != (2 if key == "toyama" else 0):
        raise ValueError("Check deleted material")
    if not keep_deleted:
        text = re.sub("<del>.*?</del>", "", text, flags=re.S)
    body = html.unescape(re.sub(r"<[^>]*>", "", text.replace("<br />", "\n")))
    return "\n".join([title, *(line.strip() for line in body.splitlines() if line.strip())])


def history(folder, cases):
    if nv.reader_digest() != nv.READER:
        raise ValueError("Frozen reader changed")
    gate = nv.field.gate
    past = gate.History()
    for path in gate.DATA.rglob("*.json"):
        if path not in (LABELS, READINGS):
            for item in gate.records(json.loads(path.read_bytes())):
                past.add(item)
    if past.operators.intersection(map(gate.key, ALIASES)):
        raise ValueError("Check prior operator aliases")
    flags = gate.screen_batch(past, cases)
    if ([row["review"] for row in flags] != [row["review"] for row in cases] or
            nv.field.w.screen(LABELS, (), unique_issuers=False) != cases):
        raise ValueError("Check prior source, operator or passage")
    texts = previous.prior(folder)
    texts.update(previous.captures(folder, previous.locked()[0], False).values())
    if len(texts) != 2978:
        raise ValueError("Missing prior texts")
    return texts


def replay(folder):
    cases = locked()
    prior = history(folder, cases)
    sources, variants = [], []
    for row in cases:
        key = row["id"]
        raw = (folder / "rail64" / (key + ".html")).read_bytes()
        if sha256(raw).hexdigest() != row["document"]:
            raise ValueError("Different HTML source")
        page = raw.decode("utf-8-sig").replace("\r\n", "\n")
        text = passage(key, page)
        sources.append((key, text))
        if (row["sha256"] != nv.field.p.audit.digest(text) or
                row["normalized"] != nv.field.p.audit.role_audit.fingerprint(dict(text=text)) or
                row["pattern"] != nv.field.p.template(text)):
            raise ValueError("Text or template changed")
        for variant, digest in row.get("variants", {}).items():
            flat = passage(key, page, keep_deleted=True)
            if nv.field.p.audit.digest(flat) != digest:
                raise ValueError("Different deleted text")
            variants.append((variant, flat))
    if (nv.field.w.overlap(sources, prior) or
            set(row["pattern"] for row in cases).intersection(map(nv.field.p.template, prior))):
        raise ValueError("Earlier passage or template")
    # Keep the conditions produced alongside each paired reading. No reranking.
    weights = nv.field.p.reader.load()
    packet = {}
    for key, text in sources + variants:
        readings = {}
        for version, fn in nv.panel.operators.VERSIONS.items():
            output = fn(text, weights)
            readings[version] = dict(nv.field.w.extract(text, output), conditions=output["condition_spans"])
        packet[key] = dict(digest=nv.field.p.audit.digest(text), length=len(text), readings=readings)
    return packet


def coverage(markers, spans):
    return [any(i <= a and j >= b for i, j in spans) for a, b in markers]


def extend(panel, packet=None):
    if packet is None:
        packet = saved()
    cases = locked()
    refs = {row["id"]: row["sha256"] for row in cases}
    for row in cases:
        refs.update(row.get("variants", {}))
    if set(refs) != set(packet):
        raise ValueError("Missing or unexpected diagnostic")
    for key, digest in refs.items():
        item = packet[key]
        nv.scope.check_item(item, digest)
        for out in item["readings"].values():
            if any(not 0 <= a < b <= item["length"] for a, b in out["conditions"]):
                raise ValueError("Condition out of bounds")
    primary, = [r for r in cases if not r["review"] and r["group"] == "operator-outage"]
    key = primary["id"]
    return previous.shuttle.append_cases(panel, [primary], {key: packet[key]})


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    args = parser.parse_args()
    packet = saved()
    if args.captures and replay(args.captures) != packet:
        raise ValueError("Changed outputs")
    nv.show("Naoetsu", extend([], packet), primary=True)
    for row in locked():
        for key in [row["id"], *row.get("variants", {})]:
            for version, out in packet[key]["readings"].items():
                print(key, version, out, "staff phrases", coverage(row.get("staff", []), out["conditions"]))


if __name__ == "__main__":
    main()
