"""Recount Salvador's municipal elevator bulletins, or run both frozen readers."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import frozen_operators as frozen

field = frozen.field
LABELS = frozen.LABELS.with_name("cabin-labels.json")
RESULTS = LABELS.with_name("cabin-readings.json")
LOCK = "8a4a275ac7c15b09a14b54f14c9aec452345178a7f8bca94b7cd4691f3b741dc"
SITE = "https://mobilidade.salvador.ba.gov.br/"
FILENAME = "cabins-20261230.json"


def download(rows):
    texts = []
    for case in rows:
        api = SITE + "wp-json/wp/v2/posts/" + str(case["post"])
        with urlopen(Request(api, headers={"User-Agent": "DetourLoop-SourceReview/1.0"}), timeout=20) as res:
            if res.url != api:
                raise ValueError("Check source redirect")
            src = json.load(res)
        if src["id"] != case["post"] or src["link"] != case["url"]:
            raise ValueError("Check permalink")
        parts = re.split(r"</p>|<br[ />]*>", src["content"]["rendered"])
        paragraphs = [html.unescape(re.sub(r"<[^>]+>", "", s)).strip() for s in parts]
        body = [s for s in paragraphs if s]
        if body[0].split(":")[0] not in ("Data da publicação", "Publicado em"):
            raise ValueError("Check publication line")
        texts.append(dict(id=case["id"], text="\n".join(body[1:])))
    return texts


def locked():
    if hashlib.sha256(LABELS.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != LOCK:
        raise ValueError("Check reference against 404ac8d")
    # Top-level studies and the later nested operator registry both predate this test.
    cases = field.w.screen(LABELS, (), unique_issuers=False)
    history, patterns = field.gate.History(), set()
    for ref in frozen.locked():
        history.add(ref)
        patterns.add(ref["pattern"])
    for row in cases:
        if history.screen(row)["review"] != row["review"] or row["pattern"] in patterns:
            raise ValueError("Reused source or operator")
    return cases


def replay(cases, captures, archive=None):
    """The public replay checks the original bodies. The private replay adds prior texts."""
    inputs = []
    for case, src in zip(cases, captures, strict=True):
        text = src["text"]
        if (case["id"] != src["id"] or field.p.audit.digest(text) != case["sha256"]
                or field.p.audit.role_audit.fingerprint(dict(text=text)) != case["normalized"]):
            raise ValueError("Original source changed")
        inputs.append((case["id"], text))
    history = set()
    if archive is not None:
        history = frozen.prior(archive)
        history.update(t for _, t in field.p.check.captured(archive, frozen.FILENAME, frozen.locked()))
        if len(history) != 1582:
            raise ValueError("Incomplete history")
    if field.w.overlap(inputs, history):
        raise ValueError("Overlapping passage")
    return field.w.analyze(cases, frozen.VERSIONS, history, inputs)


def verify(cases, packet):
    if list(packet) != [r["id"] for r in cases]:
        raise ValueError("Check bulletins and order")
    pairs = []
    for row in cases:
        item = packet[row["id"]]
        reads = item["readings"]
        if (item["digest"] != row["sha256"] or set(reads) != set(frozen.VERSIONS)
                or item["length"] <= 0):
            raise ValueError("Check source or versions")
        pair = [[row["expected"], row["affected"]]]
        for k in frozen.VERSIONS:
            out = reads[k]
            sets = [out["passenger"], out["affected"]]
            if (any(ids != sorted(set(ids)) for ids in sets)
                    or any(not 0 <= a < b <= item["length"] for a, b in out["highlights"] + out["places"])):
                raise ValueError("Invalid links or highlights")
            pair.append(sets)
        print(row["id"], "target / old / new", pair)
        pairs.append(pair)
    return field.summary("Salvador, one municipal operator", pairs)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    source = cli.add_mutually_exclusive_group()
    source.add_argument("--captures", type=Path, help="Local originals and full previous archive")
    source.add_argument("--fetch", action="store_true", help="Read two official posts without saving them")
    cli.add_argument("--record", action="store_true", help="Initial private replay only")
    args = cli.parse_args()
    if args.record and not args.captures:
        cli.error("First readings require the prior archive")
    labels = locked()
    if args.captures or args.fetch:
        raw = download(labels) if args.fetch else json.loads((args.captures / FILENAME).read_bytes())
        readings = replay(labels, raw, args.captures)
        if args.record:
            with RESULTS.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(readings, f, indent=2)
                f.write("\n")
        if readings != json.loads(RESULTS.read_bytes()):
            raise ValueError("First readings changed")
    verify(labels, json.loads(RESULTS.read_bytes()))
