"""Reproduce the 45 fresh prompts on already known station documents."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.wide_capture import FILES, load, gateway

DIGEST = "f511b109aea208330a2ace570b8df8c4902325934faf12124b87911802bcb919"
INPUTS = "2eb23e140cd7bb2a365080fe32f024347c7b55e0574bc0dfe9a5f663c3ea1095"
DATA = ROOT / "data"


def groups(private=False):
    batches = [load(split, inputs=private) for split in FILES]
    pools = {}
    for docs, _, source in batches:
        for station in sorted({d["station"] for d in docs.values()}):
            pools[station] = ({k: d for k, d in docs.items() if d["station"] == station}, source)
    return pools, [q for _, queries, _ in batches for q in queries]


def read(path, digest):
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Frozen search prompts changed")
    return json.loads(raw)


def capture():
    if gateway._mode() != "hybrid":
        raise ValueError("Requires search-only hybrid access")
    pools, _ = groups(private=True)
    prompts = read(ROOT / "artifacts/hold9-inputs.json", INPUTS)
    hits = {}
    for q in prompts:
        station = q["station"]
        docs, source = pools[station]
        for attempt in range(2):
            try:
                found = gateway._rank_documents(q["query"], station, 12, docs, source, True)
                break
            except gateway.GatewayError as problem:
                if attempt or str(problem) != "Connector unavailable or invalid response.":
                    raise
                time.sleep(1)
        if len(found) != len(docs):
            raise ValueError("Incomplete search response")
        hits[q["id"]] = found
    return dict(inputs_sha256=INPUTS, hits=hits)


def prompts():
    qs = read(DATA / "hold9.json", DIGEST)
    pools, prior = groups()
    if len(qs) != 45 or len({q["id"] for q in qs}) != 45:
        raise ValueError("Invalid sample")
    seen = {" ".join(re.findall(r"\w+", q["query"].casefold())) for q in prior + qs}
    if len(seen) != len(prior) + len(qs):
        raise ValueError("Duplicate prompt")
    for s, (docs, _) in pools.items():
        labels = [q["expected"] for q in qs if q["station"] == s]
        if sorted(map(len, labels)) != [0, 0, 1, 1, 2] or any(
                len(set(ids)) != len(ids) or set(ids) - docs.keys() for ids in labels):
            raise ValueError("Invalid station labels")
    inputs = [{k: q[k] for k in ("id", "station", "query")} for q in qs]
    raw = (json.dumps(inputs, ensure_ascii=False, indent=2) + "\n").encode()
    if hashlib.sha256(raw).hexdigest() != INPUTS:
        raise ValueError("Search inputs differ")
    return qs, raw


def evaluate():
    from tools.wide_eval import predict, counts, bm25, compare
    from editor_leads import select
    pools, _ = groups()
    qs, _ = prompts()
    record = json.loads((DATA / "hold9-hits.json").read_bytes())
    if set(record["hits"]) != {q["id"] for q in qs} or record["inputs_sha256"] != INPUTS:
        raise ValueError("Changed inputs or incomplete snapshot")
    rows = []
    for q in qs:
        docs, _ = pools[q["station"]]
        found = record["hits"][q["id"]]
        query = q["query"]
        r = predict(query, docs, found)
        for key in ["selected", "local_selected"]:
            r[key.replace("selected", "first_filter")] = r.pop(key)
        picks = select(query, docs, found)
        r["selected"] = [p["id"] for p in picks]
        r["evidence"] = [p["evidence"] for p in picks]
        r["local_selected"] = [p["id"] for p in select(query, docs, bm25(query, docs))]
        rows.append(dict(id=q["id"], station=q["station"], expected=q["expected"], **r))
    summary = compare(rows)
    for name in ("first_filter", "local_first_filter"):
        summary[name] = counts(rows, name)
    summary["vs_station"] = compare([{**r, "previous": r["first_filter"]} for r in rows])["vs_previous"]
    return dict(sha256=DIGEST, summary=summary, results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--capture", action="store_true")
    mode.add_argument("--prepare", action="store_true")
    mode.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.capture:
        print(json.dumps(capture(), separators=(",", ":")))
    elif args.prepare:
        (ROOT / "artifacts/hold9-inputs.json").write_bytes(prompts()[1])
    else:
        results = evaluate()
        path = DATA / "hold9-scores.json"
        if args.record:
            with path.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(results, f, indent=2)
                f.write("\n")
        if results != json.loads(path.read_bytes()):
            raise ValueError("Replayed results changed")
        for method, stats in results["summary"].items():
            if "precision" in stats:
                print(method, stats["correct"], "correct", stats["extra"], "extra",
                      stats["missed"], "missed", stats["unsupported"], "unsupported")
        print("Verified 45 fresh questions on 108 previously seen drafts")
