"""Verify the frozen two-line selector against two independent question sets."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.lookup_eval import DATA, CORPUS, gateway, questions, originals, score
from draft_match import select, pre_transfer

DIGEST = "df1dc051e8ac513fd02817e6044efd890875d10b896cf0ebf12deb132689ffad"


RELEASE = "e03962fdf8c16b72022b771d5c49cbd3974e002279c40729562afdadd0233282"


def prompts(release=False):
    raw = (DATA / ("release-search.json" if release else "transfer-search.json")).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != (RELEASE if release else DIGEST):
        raise ValueError("Changed transfer prompts")
    rows = json.loads(raw)
    total, supported = (25, 15) if release else (30, 18)
    if (len(rows) != total or len({r["id"] for r in rows}) != total
            or sum(bool(r["expected"]) for r in rows) != supported):
        raise ValueError("Unexpected query composition")
    old = questions()[0] + questions(True)[0] + originals() + originals(True)
    if release:
        old += prompts()
    seen = {normalized(q) for q in old}
    for q in rows:
        key = normalized(q)
        if key in seen:
            raise ValueError("Repeated prompt")
        if q["station"] not in gateway.STATIONS or len(q["query"]) > 300:
            raise ValueError("Invalid input")
        seen.add(key)
    return rows


def normalized(q):
    return " ".join(re.findall(r"\w+", q["query"].casefold()))


def capture(release=False):
    if os.getenv("DETOUR_PINECONE") != "hybrid" or gateway._corpus()[1] != CORPUS:
        raise ValueError("Requires the existing private hybrid connector")
    results = {}
    for q in prompts(release):
        for attempt in range(2):
            try:
                results[q["id"]] = gateway.search(q["query"], q["station"])
                break
            except gateway.GatewayError as problem:
                if attempt or str(problem) != "Connector unavailable or invalid response.":
                    raise
                time.sleep(1)
    return dict(corpus=CORPUS, questions_sha256=RELEASE if release else DIGEST, hits=results)


def evaluate(selector, release=False):
    docs, tag = gateway._corpus()
    snapshot = json.loads((DATA / ("release-hits.json" if release else "transfer-hits.json")).read_bytes())
    if tag != CORPUS or snapshot["corpus"] != tag or snapshot["questions_sha256"] != (RELEASE if release else DIGEST):
        raise ValueError("Mismatched snapshot")
    return score(prompts(release), docs, snapshot["hits"], selector)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--capture", action="store_true")
    mode.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.capture:
        print(json.dumps(capture(args.release), separators=(",", ":")))
        return
    result = evaluate(select if args.release else pre_transfer, args.release)
    path = DATA / ("search-release.json" if args.release else "search-audit.json")
    if args.record:
        with path.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(result, f, indent=2)
            f.write("\n")
    if result != json.loads(path.read_bytes()):
        raise ValueError("Frozen search audit changed")
    current = evaluate(select, args.release)
    print("Current retest", current["refined"], current["lost"])
    for key in ("hybrid", "refined", "lost"):
        print(key, result[key])


if __name__ == "__main__":
    main()
