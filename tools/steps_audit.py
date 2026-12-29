"""Verify the frozen controls and the ordered, unnumbered lift exercise."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import lift_steps
import passenger_review
from tools import operator_gate, purpose_audit, role_audit

REPORT=ROOT/"data"/"steps-trial.json"


def audit():
    history,_=purpose_audit.audit()
    rows=role_audit.read("steps-sources")["rows"]
    for result,label in zip(operator_gate.screen_batch(history,rows),rows,strict=True):
        expected=[] if label["group"]=="operator-outage" else ["outside direct operator outages"]
        if result["review"]!=expected:
            raise ValueError(f"Check exposure of {label['id']}")
    for item in role_audit.read("steps-west"):
        history.add(item)
        history.hashes.update(item["sha256"])
        history.hashes.update(item["normalized"])
    return history,rows


def variants(text):
    """Edit the labeled lines independent of the application reader."""
    yield "original",None,text
    yield "spacing",None," \n  ".join(text.splitlines())
    lines=text.splitlines()
    numbered=[i for i,line in enumerate(lines) if re.search(r"\b(?:up|down)\b",line)]
    if len(numbered)!=3:
        raise ValueError("Check original movement lines")
    for step,i in enumerate(numbered,1):
        changed=lines.copy()
        changed[i]=re.sub(r"\b(up|down)\b",lambda m:{"up":"down","down":"up"}[m[0]],lines[i],count=1)
        yield "reverse",step,"\n".join(changed)
        yield "omit",step,"\n".join(lines[:i]+lines[i+1:])


def run(rows,first,folder):
    texts=json.loads((folder/"steps28.json").read_bytes())
    weights=passenger_review.load()
    for y,p,t in zip(rows,first,texts,strict=True):
        if (hashlib.sha256(t.encode()).hexdigest()!=y["sha256"]
                or role_audit.fingerprint(dict(text=t))!=y["normalized"]):
            raise ValueError("Changed capture for "+y["id"])
        value=passenger_review.predict(t,weights)
        if p!=dict(id=y["id"],ids=value["model"],evidence=value["evidence"],paths=value["paths"],
                   locations=len(value["description_spans"])):
            raise ValueError("Previous reading changed")
    # Use the two journeys separately. Headings are retained. Empty lines
    # were already removed by the capture and are not part of this split.
    lines=texts[0].splitlines()
    outcomes=[]
    for i,block in enumerate((lines[11:16],lines[16:]),1):
        text="\n".join(block)
        source=passenger_review.predict(text,weights)
        for edit,step,draft in variants(text):
            observed=passenger_review.predict(draft,weights)
            result=lift_steps.compare(source["steps"],observed["steps"])
            outcomes.append(dict(journey=i,edit=edit,step=step,source_ids=source["model"],
                                 draft_ids=observed["model"],result=result))
    return outcomes


def check(expected,outcomes):
    expected_order=[("original",None),("spacing",None)]+[
        (edit,pos) for pos in (1,2,3) for edit in ("reverse","omit")]
    if [(o["journey"],o["edit"],o["step"]) for o in outcomes]!=[
            (n,k,v) for n in (1,2) for k,v in expected_order]:
        raise ValueError("The set of trials changed")
    counts=Counter()
    for row in outcomes:
        result=row["result"]
        step=row["step"]
        actual=expected[row["journey"]-1].copy()
        if row["edit"]=="omit":
            del actual[step-1]
        elif row["edit"]=="reverse":
            actual[step-1]={"up":"down","down":"up"}[actual[step-1]]
        counts[row["edit"]]+=1
        if (row["source_ids"] or row["draft_ids"] or not result or not result["hold"]
                or result["first"]!=step or result["source"]!=expected[row["journey"]-1]
                or result["draft"]!=actual or result["status"]!=("different" if step else "same")):
            counts["errors"]+=1
    return dict(counts)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",type=Path)
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    _,rows=audit()
    first=role_audit.read("steps-first")
    for y,p in zip(rows,first,strict=True):
        if y["id"]!=p["id"] or y["expected"] or p["ids"] or p["paths"]:
            raise ValueError("First-pass record changed")
    print("No lift IDs across",dict(Counter(y["group"] for y in rows)))
    if args.record and not args.captures:
        parser.error("Provide the original captures")
    if args.captures:
        actual=run(rows,first,args.captures)
        if args.record:
            with REPORT.open("x",encoding="utf-8",newline="\n") as out:
                json.dump(actual,out,indent=2)
                out.write("\n")
        if actual!=role_audit.read("steps-trial"):
            raise ValueError("A movement comparison changed")
    scores=check(rows[0]["steps"],role_audit.read("steps-trial"))
    print("Ordered movements",scores)
    if scores.get("errors"):
        raise ValueError("Review movements and missed edits")


if __name__=="__main__":
    main()
