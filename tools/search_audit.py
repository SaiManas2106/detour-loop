"""Verify the frozen two-line selector against 30 independently labeled questions."""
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


def prompts():
    raw = (DATA / "transfer-search.json").read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Changed transfer prompts")
    rows = json.loads(raw)
    if (len(rows) != 30 or len({r["id"] for r in rows}) != 30
            or sum(bool(r["expected"]) for r in rows) != 18):
        raise ValueError("Unexpected query composition")
    old = questions()[0] + questions(True)[0] + originals() + originals(True)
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


def capture():
    if os.getenv("DETOUR_PINECONE") != "hybrid" or gateway._corpus()[1] != CORPUS:
        raise ValueError("Requires the existing private hybrid connector")
    results = {}
    for q in prompts():
        for attempt in range(2):
            try:
                results[q["id"]] = gateway.search(q["query"], q["station"])
                break
            except gateway.GatewayError as problem:
                if attempt or str(problem) != "Connector unavailable or invalid response.":
                    raise
                time.sleep(1)
    return dict(corpus=CORPUS, questions_sha256=DIGEST, hits=results)


def evaluate(selector):
    docs, tag = gateway._corpus()
    snapshot = json.loads((DATA / "transfer-hits.json").read_bytes())
    if tag != CORPUS or snapshot["corpus"] != tag or snapshot["questions_sha256"] != DIGEST:
        raise ValueError("Mismatched snapshot")
    return score(prompts(), docs, snapshot["hits"], selector)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--capture", action="store_true")
    mode.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.capture:
        print(json.dumps(capture(), separators=(",", ":")))
        return
    result = evaluate(pre_transfer)
    path = DATA / "search-audit.json"
    if args.record:
        with path.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(result, f, indent=2)
            f.write("\n")
    if result != json.loads(path.read_bytes()):
        raise ValueError("Frozen search audit changed")
    current = evaluate(select)
    print("Current retest", current["refined"], current["lost"])
    for key in ("hybrid", "refined", "lost"):
        print(key, result[key])


if __name__ == "__main__":
    main()
