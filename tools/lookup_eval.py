"""Compare candidate selection on the exact same Pinecone hybrid responses."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pinecone_gateway as gateway
from tools.editor_search import CORPUS, questions, ranking
from draft_match import select

DATA=ROOT/"data"
DIGEST="e15f7fb6bd783dcf6eeeee2e6381f7fca8a95d7ec6526d50b0ec63454899fe72"


def originals():
    raw=(DATA/"fresh-search.json").read_bytes().replace(b"\r\n",b"\n")
    if hashlib.sha256(raw).hexdigest()!=DIGEST:
        raise ValueError("Frozen search prompts changed")
    rows=json.loads(raw)
    if len(rows)!=30 or len({r["id"] for r in rows})!=30:
        raise ValueError("Missing or repeated question")
    return rows


def capture():
    """Only public synthetic prompts are authorized, no incoming user text."""
    if os.getenv("DETOUR_PINECONE")!="hybrid" or gateway._corpus()[1]!=CORPUS:
        raise ValueError("Needs the private hybrid connector and original bulletin set")
    # Keep search inputs completely separate from relevance judgments.
    queries=[(q["id"],q["query"],q["station"]) for q in originals()]
    hits={}
    for key,query,station in queries:
        try:
            hits[key]=gateway.search(query,station)
        except gateway.GatewayError as problem:
            if str(problem)!="Connector unavailable or invalid response.":
                raise
            time.sleep(1)
            hits[key]=gateway.search(query,station)
    return dict(corpus=CORPUS,questions_sha256=DIGEST,hits=hits)


def counts(results,method):
    hit=extra=missed=exact=answerable=supported=false=0
    for r in results:
        correct,pred=set(r["expected"]),set(r[method])
        hit+=len(correct & pred)
        extra+=len(pred-correct)
        missed+=len(correct-pred)
        exact+=int(correct==pred)
        answerable+=int(bool(correct))
        supported+=int(bool(correct & pred))
        false+=int(not correct and bool(pred))
    return dict(questions=len(results),answerable=answerable,found=supported,
        controls=len(results)-answerable,unsupported=false,correct=hit,extra=extra,missed=missed,
        precision=round(hit/(hit+extra),6) if hit+extra else None,
        recall=round(hit/(hit+missed),6) if hit+missed else None,exact=exact)


def score(rows,docs,hits,selector=select):
    if set(hits)!={q['id'] for q in rows}:
        raise ValueError("Missing search responses")
    results=[]
    for q in rows:
        found=hits[q["id"]]
        ids=ranking(found,"hybrid")
        if len(set(ids))!=len(ids) or any(
                docs[k]["station"]!=q["station"] for k in ids+q["expected"]):
            raise ValueError("Unexpected station or repeat")
        for mode in ("semantic","bm25"):
            ranking(found,mode)
        chosen=selector(q["query"],docs,found)
        refined=[r["id"] for r in chosen]
        if len(refined)>2 or len(set(refined))!=len(refined) or not set(refined)<=set(ids):
            raise ValueError("Selection must come from returned documents")
        results.append(dict(id=q["id"],expected=q["expected"],hybrid=ids[:2],refined=refined,
                            evidence=[item["evidence"] for item in chosen]))
    lost={r["id"]:sorted((set(r["expected"])&set(r["hybrid"]))-set(r["refined"])) for r in results}
    return dict(hybrid=counts(results,"hybrid"),refined=counts(results,"refined"),
                lost={k:v for k,v in lost.items() if v},results=results)


def evaluate(selector=select):
    docs,tag=gateway._corpus()
    if tag!=CORPUS:
        raise ValueError("Check bulletin collection")
    report={}
    for hard,filename in [(False,"search-transfer"),(True,"search-challenge")]:
        prior=json.loads((DATA/(filename+".json")).read_bytes())
        report[filename]=score(questions(hard)[0],docs,prior["hits"],selector)
    live=json.loads((DATA/"fresh-hits.json").read_bytes())
    if live["corpus"]!=tag or live["questions_sha256"]!=DIGEST:
        raise ValueError("Search snapshot mismatch")
    report["fresh-search"]=score(originals(),docs,live["hits"],selector)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--capture",action="store_true")
    mode.add_argument("--record",action="store_true")
    args=parser.parse_args()
    if args.capture:
        print(json.dumps(capture(),separators=(",",":")))
        return
    report=evaluate()
    path=DATA/"lookup-results.json"
    if args.record:
        with path.open("x",encoding="utf-8",newline="\n") as f:
            json.dump(report,f,indent=2)
            f.write("\n")
    if json.loads(path.read_bytes())!=report:
        raise SystemExit("Lookup selection differs from the frozen report")
    for title,group in report.items():
        print(title,{k:v for k,v in group.items() if k!="results"})
    print("Reproduced 70 queries from stored Pinecone rankings.")


if __name__=="__main__":
    try:
        main()
    except (ValueError,gateway.GatewayError) as problem:
        raise SystemExit(str(problem)) from None
