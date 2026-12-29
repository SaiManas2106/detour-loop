"""Verify the offline replay or explicitly test the same watchlist via a private Sprite."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import desk
import pinecone_gateway as gateway
from tools import replay


def project(trace):
    states=replay.observations(trace)
    # The original run predates the additional review rule. Apply today's rule
    # to its historical inputs without changing a single recorded decision.
    projected=[]
    for row,step in zip(trace,(r for items in states.values() for r in items),strict=True):
        leads=step["additional_review"]
        item={**row,"additional_review":leads}
        if leads:
            notices=[r for r in desk.ADVISORIES if r["station"]==row["station"]]
            state=desk.engine.inspect(notices,row["at"])
            if desk.fingerprint([state,step["drafts"]])!=row["version"]:
                raise ValueError("Original version failed reconstruction")
            item["version"]=desk.fingerprint([state,step["drafts"],leads])
        projected.append(item)
    return projected


def compare(expected,actual):
    if len(actual)!=len(expected):
        raise ValueError("Incomplete watchlist")
    # Normalize Python tuples in a fresh batch exactly as the JSON log does.
    rows=json.loads(json.dumps(actual))
    fields=("station","at","previous","status","connector","version",
            "references","held","recheck","suggestions","additional_review")
    hits=scores=0
    for target,r in zip(expected,rows,strict=True):
        r.setdefault("additional_review",[])
        changed=[k for k in fields if k not in r or r[k]!=target[k]]
        if changed:
            raise ValueError("Decision or history changed in "+", ".join(changed))
        if len(target["hits"])!=len(r["hits"]):
            raise ValueError("Candidate count changed")
        for a,b in zip(target["hits"],r["hits"],strict=True):
            if any(a[k]!=b[k] for k in ("id","position","ranks")):
                raise ValueError("Candidate order or rank changed")
            hits+=1
            scores+=a["score"]==b["score"]
    # project() verified the historical hashes. These versions cover today's
    # additional editor checks and must never be treated as legacy hashes.
    if scores!=hits:
        raise ValueError("Candidate score changed")
    return dict(observations=len(rows),stations=len({r["station"] for r in rows}),
                retrieval=dict(Counter(r["connector"] for r in rows)),ranked_hits=hits,
                identical_scores=scores,additional_checks=sum(len(r["additional_review"]) for r in rows))


def verify(live=False):
    expected=project(desk.read("sprite-trace.json"))
    digest=hashlib.sha256(replay.page().encode("utf-8")).hexdigest()
    result=dict(mode="offline",replay_sha256=digest)
    if not live:
        result.update(recorded_observations=len(expected))
        return result
    if os.getenv("DETOUR_PINECONE")!="hybrid":
        raise ValueError("Live verification requires hybrid retrieval on the project Sprite")
    result.update(mode="live",probe=gateway._probe())
    with tempfile.TemporaryDirectory(prefix="detour-verify-") as folder:
        runtime=desk.Desk(Path(folder)/"review.sqlite")
        rows=[]
        for row in runtime.batch(include_ranks=True):
            if row["connector"] in ("empty","unavailable"):
                raise ValueError("Fresh connector query failed")
            rows.append(row)
    result.update(compare(expected,rows))
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live",action="store_true",
                        help="Use the private connector for probe and fresh batch reads")
    args=parser.parse_args()
    try:
        print(json.dumps(verify(args.live),sort_keys=True))
    except (ValueError,gateway.GatewayError) as exc:
        sys.exit(str(exc))
