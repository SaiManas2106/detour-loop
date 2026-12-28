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
from draft_match import select, revised
from tools.strict_filter import select as strict

DATA=ROOT/"data"
DIGEST="e15f7fb6bd783dcf6eeeee2e6381f7fca8a95d7ec6526d50b0ec63454899fe72"
FINAL="b357042429fda4a0e4ab1621c0a9330dc75a6461deaee631f97cbbea16730766"


def originals(final=False):
    raw=(DATA/("final-search.json" if final else "fresh-search.json")).read_bytes().replace(b"\r\n",b"\n")
    if hashlib.sha256(raw).hexdigest()!=(FINAL if final else DIGEST):
        raise ValueError("Frozen search prompts changed")
    rows=json.loads(raw)
    if len(rows)!=(20 if final else 30) or len({r["id"] for r in rows})!=len(rows):
        raise ValueError("Missing or repeated question")
    return rows


def capture(final=False):
    """Only public synthetic prompts are authorized, no incoming user text."""
    if os.getenv("DETOUR_PINECONE")!="hybrid" or gateway._corpus()[1]!=CORPUS:
        raise ValueError("Needs the private hybrid connector and original bulletin set")
    # Keep search inputs completely separate from relevance judgments.
    queries=[(q["id"],q["query"],q["station"]) for q in originals(final)]
    hits={}
    for key,query,station in queries:
        try:
            hits[key]=gateway.search(query,station)
        except gateway.GatewayError as problem:
            if str(problem)!="Connector unavailable or invalid response.":
                raise
            time.sleep(1)
            hits[key]=gateway.search(query,station)
    return dict(corpus=CORPUS,questions_sha256=FINAL if final else DIGEST,hits=hits)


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


def evaluate(selector=select,final=False):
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
    if final:
        final_hits=json.loads((DATA/"final-hits.json").read_bytes())
        if final_hits["corpus"]!=tag or final_hits["questions_sha256"]!=FINAL:
            raise ValueError("Final snapshot mismatch")
        report["final-search"]=score(originals(True),docs,final_hits["hits"],selector)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final",action="store_true",help="Include the second independent challenge")
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--capture",action="store_true")
    mode.add_argument("--record",action="store_true")
    args=parser.parse_args()
    if args.capture:
        print(json.dumps(capture(args.final),separators=(",",":")))
        return
    if evaluate(strict)!=json.loads((DATA/"lookup-results.json").read_bytes()):
        raise SystemExit("The first filter study changed")
    report=evaluate(revised,final=args.final)
    path=DATA/("lookup-final.json" if args.final else "lookup-revised.json")
    if args.record:
        with path.open("x",encoding="utf-8",newline="\n") as f:
            json.dump(report,f,indent=2)
            f.write("\n")
    if json.loads(path.read_bytes())!=report:
        raise SystemExit("Lookup selection differs from the frozen report")
    if args.final:
        current=evaluate(final=True)
        if any(group["lost"] for group in current.values()):
            raise SystemExit("Current suggestions lost a previously relevant top-two line")
        for key,group in current.items():
            print("Current retest",key,group["refined"])
    for title,group in report.items():
        print(title,{k:v for k,v in group.items() if k!="results"})
    print("Reproduced",sum(g["hybrid"]["questions"] for g in report.values()),"queries from stored Pinecone rankings.")


if __name__=="__main__":
    try:
        main()
    except (ValueError,gateway.GatewayError) as problem:
        raise SystemExit(str(problem)) from None
