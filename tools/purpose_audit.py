"""Replay purpose-specific lift extraction with a separate rail and housing denominator."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import access_reader as baseline
import passenger_review as current
from tools import direction_retest, metro_audit, operator_gate, role_audit, status_audit, unnumbered
from tools.context_eval import metrics


def audit():
    history,_=metro_audit.audit()
    rows=role_audit.read("direction-roles")["rows"]
    for result,label in zip(operator_gate.screen_batch(history,rows),rows,strict=True):
        expected=[] if label["group"]=="operator-outage" else ["outside direct operator outages"]
        if result["review"]!=expected:
            raise ValueError(f"Check exposure of {label['id']}")
    return history,rows


def measure(reader,rows,folder):
    out=[]
    weights=reader.load()
    texts=json.loads((folder/"roles27.json").read_bytes())
    for y,t in zip(rows,texts,strict=True):
        if (hashlib.sha256(t.encode()).hexdigest()!=y["sha256"]
                or role_audit.fingerprint(dict(text=t))!=y["normalized"]):
            raise ValueError("Check capture for "+y["id"])
        r=reader.predict(t,weights)
        out.append(dict(id=y["id"],ids=r["model"],evidence=r["evidence"],
                        goods=sorted({m["id"] for m in r.get("goods",[])})))
    return out


def summary(rows,predictions):
    groups={"rail":[],"first":[],"other":[],"housing":[]}
    seen=set()
    for y,p in zip(rows,predictions,strict=True):
        # The reader also retains offsets for rejected numeric candidates.
        if y["id"]!=p["id"] or not set(p["ids"]).issubset(p["evidence"]):
            raise ValueError("Source order or evidence changed")
        if y["group"]!="operator-outage":
            groups[y["group"]].append((y,p))
            continue
        groups["rail"].append((y,p))
        groups.setdefault(y["agency"],[]).append((y,p))
        key=y["agency"],y["template"]
        if key not in seen:
            groups["first"].append((y,p))
            seen.add(key)
    return {group:dict(n=len(pairs),**{out:metrics((set(y[target]),set(p[out])) for y,p in pairs)
                           for target,out in (("expected","ids"),("goods","goods"))})
            for group,pairs in groups.items()}


def variants(y,t):
    """Make edits without consulting predictions. Mutations use registered line numbers."""
    first,second=y["paths"]
    a,b=first["line"],second["line"]
    lines=t.split("\n")
    x,colon,s=lines[a].partition(":")
    z,other,u=lines[b].partition(":")
    if not colon or not other or x==z:
        raise ValueError("Check original headings")

    def build(one,two):
        copy=lines.copy()
        copy[a],copy[b]=one,two
        return "\n".join(copy)

    yield "original",t,0
    yield "reordered",build(lines[b],lines[a]),0
    yield "exchanged",build(x+":"+u,z+":"+s),2
    numbers=list(re.finditer(r"\bn\.\s*(\d+)",u))
    if [m[1] for m in numbers]!=second["ids"] or len(numbers)!=2:
        raise ValueError("Check reversal")
    one,two=numbers
    reverse=u[:one.start(1)]+two[1]+u[one.end(1):two.start(1)]+one[1]+u[two.end(1):]
    yield "reversed",build(lines[a],z+":"+reverse),1


def trial(folder):
    results=[]
    weights=current.load()
    for i,y in enumerate(metro_audit.audit()[1]):
        if not y["paths"]:
            continue
        text=metro_audit.article((folder/f"amt26-{i}.html").read_bytes())
        if hashlib.sha256(text.encode()).hexdigest()!=y["sha256"]:
            raise ValueError("Article changed")
        source=current.predict(text,weights)
        for edit,draft,expected in variants(y,text):
            reading=current.predict(draft,weights)
            # Contrast the same signals. The previous comparison could hold the
            # whole draft but supplied no indication of which direction changed.
            flat=baseline.compare(source,reading["model"])
            check=current.compare_directions(source,reading)
            results.append(dict(id=y["id"],edit=edit,expected=expected,
                ids_match=flat["status"]=="same",held=flat["hold"],status=check["status"],
                changes=sum(not row["same"] for row in check["rows"]),still_held=check["hold"],
                matched_assistance=source["assisted"]==reading["assisted"]==y["assisted"]))
    return results


def check_trial(records):
    changes={"original":0,"reordered":0,"exchanged":2,"reversed":1}
    cases={(y["id"],edit) for y in metro_audit.audit()[1] if y["paths"] for edit in changes}
    if {(r["id"],r["edit"]) for r in records}!=cases or len(records)!=len(cases):
        raise ValueError("Missing or repeated variants")
    for r in records:
        if (not all(r[k] for k in ("ids_match","held","still_held","matched_assistance"))
                or r["expected"]!=changes[r["edit"]] or r["changes"]!=r["expected"]
                or r["status"]!=("different" if r["changes"] else "same")):
            raise ValueError("Review direction results")
    return dict(drafts=len(records),changed=sum(bool(r["expected"]) for r in records),
                identified=sum(r["status"]=="different" for r in records),
                control_changes=sum(r["changes"] for r in records if not r["expected"]),
                mismatched_directions=sum(r["changes"] for r in records),
                held=sum(r["still_held"] for r in records))


def regress(folder):
    _,rows=metro_audit.audit()
    if metro_audit.measure(current,rows,folder)!=role_audit.read("direction-metro-retest"):
        raise ValueError("Metro readings changed")
    old=direction_retest.reread(unnumbered.audit()[1],role_audit.read("direction-parking"),folder,current)
    if old!=role_audit.read("direction-retest"):
        raise ValueError("Check earlier retest")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",type=Path)
    parser.add_argument("--record",action="store_true")
    parser.add_argument("--current",action="store_true")
    args=parser.parse_args()
    _,rows=audit()
    if args.record and not args.captures:
        parser.error("Provide the original files")
    name="direction-roles-retest" if args.current else "direction-roles-first"
    if args.captures:
        actual=measure(current if args.current else baseline,rows,args.captures)
        if args.current:
            actual=dict(passages=actual,drafts=trial(args.captures))
            check_trial(actual["drafts"])
            regress(args.captures)
        if args.record:
            with (ROOT/"data"/(name+".json")).open("x",encoding="utf-8",newline="\n") as out:
                json.dump(actual,out,indent=2)
                out.write("\n")
        if actual!=role_audit.read(name):
            raise ValueError("Replayed results changed")
    data=role_audit.read(name)
    if args.current:
        print("Earlier unchanged readings",status_audit.regression(bool(args.captures),current))
        print("Direction comparison",check_trial(data["drafts"]))
        data=data["passages"]
        for y,p in zip(rows,data,strict=True):
            if sorted(y["expected"])!=sorted(p["ids"]) or sorted(y["goods"])!=sorted(p["goods"]):
                raise ValueError("Check reading of "+y["id"])
    for group,result in summary(rows,data).items():
        print(group,result["n"],result["ids"])
        if group=="housing":
            print("Goods use",result["goods"])


if __name__=="__main__":
    main()
