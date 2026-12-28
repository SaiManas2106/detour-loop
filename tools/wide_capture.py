"""Private, explicitly authorized Pinecone runs for the frozen fictional drafts."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pinecone_gateway as gateway

FILES = {
    "dev": "d5429a3c9c98bbb56c55cdb48fab8991270ac3b4d3b77f842de7e76f12f7436f",
    "test": "d62d69b3f7f2743ef891c142cf2fd067ce4b13f70d77f35aa7901ec9ba6bcfb1",
}
INPUTS = {
    "dev": "44d8d27127c144ed037405b570b897536712efd22cf05a9ea45e422de600d3de",
    "test": "0b97514b51f384846c2e9784e7431a7184e05759b2f6c309db49456ac423a42d",
}
STATIONS = {"dev": ("elm", "larch", "forge", "marsh"),
            "test": ("glen", "summit", "pier", "canal", "orchard")}


def load(split, inputs=False):
    path = (ROOT / "artifacts" / f"wide-{split}-inputs.json" if inputs else
            ROOT / "data" / f"wide-{split}.json")
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != (INPUTS if inputs else FILES)[split]:
        raise ValueError("Frozen search inputs have changed")
    batch = json.loads(raw)
    for group, n, field in (("docs", 12, "text"), ("questions", 8, "query")):
        rows = batch[group]
        if (len(rows) != n * len(STATIONS[split]) or
                len({row["id"] for row in rows}) != len(rows) or
                len({row[field].casefold() for row in rows}) != len(rows) or
                any(sum(r["station"] == s for r in rows) != n for s in STATIONS[split])):
            raise ValueError("Unexpected station, duplicate or wrong batch size")
    docs = {r["id"]: r for r in batch["docs"]}
    for key, row in docs.items():
        if (set(row) != {"id", "station", "text"} or
                not re.fullmatch(row["station"] + r"\d\d", key)):
            raise ValueError("Unexpected draft fields or IDs")
    for q in batch["questions"]:
        if inputs:
            if set(q) != {"id", "station", "query"}:
                raise ValueError("Send only search inputs to the Sprite")
        elif any(docs[k]["station"] != q["station"] for k in q["expected"]):
            raise ValueError("Cross-station reference")
    canonical = json.dumps(batch["docs"], sort_keys=True, separators=(",", ":")).encode()
    return docs, batch["questions"], "wide-v1-" + hashlib.sha256(canonical).hexdigest()


def prepare(split):
    docs, questions, _ = load(split)
    inputs = dict(docs=list(docs.values()),
                  questions=[{k: q[k] for k in ("id", "station", "query")} for q in questions])
    raw = (json.dumps(inputs, ensure_ascii=False, indent=2) + "\n").encode()
    if hashlib.sha256(raw).hexdigest() != INPUTS[split]:
        raise ValueError("Unexpected public input")
    dest = ROOT / "artifacts"
    dest.mkdir(exist_ok=True)
    (dest / f"wide-{split}-inputs.json").write_bytes(raw)


def seed():
    if gateway._mode() != "hybrid":
        raise ValueError("Requires the existing hybrid index")
    original, source = gateway._corpus()
    if source != "editor-8b93db2db51a52b22b76e6c3b451b8a1d6e7750a37a1aec3e2cac9ad472f5b91":
        raise ValueError("Unexpected original corpus")
    seen = set(original)
    batches = []
    for split in FILES:
        docs, _, tag = load(split, inputs=True)
        if seen.intersection(docs):
            raise ValueError("Overlapping document IDs")
        seen.update(docs)
        batches.append([{"_id": k, "station": d["station"], "source": tag, "text": d["text"]}
                        for k, d in docs.items()])
    for batch in batches:
        result = gateway._request(gateway.DOCS + "/upsert", {"documents": batch})
        if result.get("upserted_count") != len(batch):
            raise gateway.GatewayError("Upload count was not confirmed. Restore search only.")
        print(f"Accepted {len(batch)} fictional lines", flush=True)


def capture(split):
    if gateway._mode() != "hybrid":
        raise ValueError("Requires hybrid search")
    docs, queries, source = load(split, inputs=True)
    hits = {}
    for q in queries:
        station = q["station"]
        pool = {k: d for k, d in docs.items() if d["station"] == station}
        for attempt in range(2):
            try:
                found = gateway._rank_documents(q["query"], station, 12, pool, source, True)
                break
            except gateway.GatewayError as problem:
                if attempt or str(problem) != "Connector unavailable or invalid response.":
                    raise
                time.sleep(1)
        if {r["id"] for r in found} != set(pool):
            raise ValueError("Incomplete station results")
        hits[q["id"]] = found
    return dict(corpus=source, inputs_sha256=INPUTS[split], hits=hits)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "seed", "dev", "test"])
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    if args.action == "prepare":
        for key in FILES:
            prepare(key)
    elif args.action == "seed":
        if not args.confirm:
            parser.error("Requires explicit approval for both batches and --confirm")
        seed()
    else:
        print(json.dumps(capture(args.action), separators=(",", ":")))
