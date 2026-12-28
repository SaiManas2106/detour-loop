"""Verify the frozen advisory comparisons offline. No adjustments from labels."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from language import references, canonical, RX
from tools.language_eval import THIRD, FOURTH, metrics

DATA=ROOT/"data"
DIGESTS={
    "real-boston":"449524338aa58ea11547730bbdbd3ca9e1963ea8a8b04526cc6a38c4617e8c67",
    "real-recent":"7b2dc4a57dfe9d0cf4f0447d7338400e00420016a6e229f11113f43070a88dc1",
    "second-review":"b645afb1e41138ab29f96d3cb51110b1a12d87bd0c196447616e7a33ae385304",
}
TARGET=DATA/"agency-results.json"


def frozen(name):
    raw=(DATA/(name+".json")).read_bytes().replace(b"\r\n",b"\n")
    if hashlib.sha256(raw).hexdigest()!=DIGESTS[name]:
        raise ValueError(f"{name} has changed since the evaluation was registered")
    return json.loads(raw)


def interval(k,n):
    """Descriptive Wilson interval. Correlated observations limit inference."""
    if not n:
        return None
    z=1.959963984540054
    p=k/n
    scale=1+z*z/n
    centre=(p+z*z/(2*n))/scale
    half=z*math.sqrt((p*(1-p)+z*z/(4*n))/n)/scale
    return [round(max(0,centre-half),6),round(min(1,centre+half),6)]


def score(row,reader=FOURTH):
    text=row["text"]
    own=canonical(row["lift"] or "")
    item={"id":str(row["id"])}
    for method,grammar,literal in [("prior",THIRD,False),("literal",reader,True),("reader",reader,False)]:
        evidence=list(references(text,own,literal,grammar))
        for ref in evidence:
            pos,n=ref["offset"],ref["length"]
            if not (0<=pos<pos+n<=len(text)) or canonical(text[pos:pos+n],own)!=ref["to"]:
                raise ValueError("Invalid source span in "+item["id"])
        item[method]=sorted({ref["to"] for ref in evidence}-{own})
        if method=="reader":
            item["references"]=evidence
    # Compare only after predictions have been made from original inputs.
    item["expected"]=sorted({canonical(v,own) for v in row["expected"]}-{own})
    if "" in item["expected"]:
        raise ValueError("Unsupported reference format")
    return item


def report(rows):
    measures={}
    for method in ("prior","literal","reader"):
        m=metrics(rows,method)
        tp,fp,fn=m["tp"],m["fp"],m["fn"]
        m["precision_interval"]=interval(tp,tp+fp)
        m["recall_interval"]=interval(tp,tp+fn)
        measures[method]=m
    r,prev=measures["reader"],measures["prior"]
    positives=sum(bool(x["expected"]) for x in rows)
    lost=[(x["id"],sorted((set(x["expected"])&set(x["prior"]))-set(x["reader"]))) for x in rows]
    lost=[list(item) for item in lost if item[1]]
    links=r["tp"]+r["fn"]
    eligible=bool(links and r["tp"]+r["fp"])
    gates=(20*r["tp"]>=19*(r["tp"]+r["fp"]) and
           55*r["tp"]>=50*links and r["tp"]>=prev["tp"])
    return dict(cases=len(rows),positives=positives,controls=len(rows)-positives,
        links=links,lost=lost,meets_point_targets=gates if eligible else None,metrics=measures)


def evaluate(reader=FOURTH):
    early,recent=frozen("real-boston"),frozen("real-recent")
    raw=early+recent
    if len({str(x["id"]) for x in raw})!=len(raw):
        raise ValueError("Overlapping alerts")
    second=frozen("second-review")
    for i,(r,h) in enumerate(zip(raw,second,strict=True)):
        if h["n"]!=i or sorted(h["expected"])!=sorted(r["expected"]):
            raise ValueError("Independent judgments differ. Preserve and adjudicate.")
    details=[score(r,reader) for r in raw]
    groups={"all":report(details),"early":report(details[:len(early)]),"december":report(details[len(early):])}
    for key,predicate in {
        "api":lambda x:x["source"]=="api-v3",
        "archive":lambda x:x["source"]=="lamp",
        "different_wording":lambda x:not x["near_prior"],
        "new_since_training":lambda x:x["novel_pre2024"],
        "new_in_december":lambda x:x["novel_predecember"],
    }.items():
        groups[key]=report([d for d,x in zip(details[len(early):],recent,strict=True) if predicate(x)])
    groups["distractors"]=report([d for d in details if not d["expected"] and d["literal"]])
    groups["unambiguous"]=report([d for d,h in zip(details,second,strict=True) if not h["uncertain"]])
    return {"groups":groups,"details":details}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true",help="Save once after freezing the reader and data")
    parser.add_argument("--current",action="store_true",help="Recheck the development fixes, not a new test")
    args=parser.parse_args()
    target=DATA/"refined-results.json" if args.current else TARGET
    output=evaluate(RX if args.current else FOURTH)
    payload=json.dumps(output,indent=2,ensure_ascii=False)+"\n"
    if args.record:
        with target.open("x",encoding="utf-8",newline="\n") as f:
            f.write(payload)
    elif target.read_text(encoding="utf-8")!=payload:
        raise SystemExit("Results differ. Preserve the frozen measurement.")
    for key,g in output["groups"].items():
        print(key,g["cases"],"notices",g["links"],"links")
        for method,m in g["metrics"].items():
            print(" ",method,"exact/TP/FP/FN",m["exact"],m["tp"],m["fp"],m["fn"])
    print("Verified",len(output["details"]),"MassDOT notices, two AI label passes.",target.name)


if __name__=="__main__":
    main()
