"""Replay purpose-specific lift extraction with a separate rail and housing denominator."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import access_reader as baseline
from tools import metro_audit, operator_gate, role_audit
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


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",type=Path)
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    _,rows=audit()
    if args.record and not args.captures:
        parser.error("Provide the original files")
    name="direction-roles-first"
    if args.captures:
        actual=measure(baseline,rows,args.captures)
        if args.record:
            with (ROOT/"data"/(name+".json")).open("x",encoding="utf-8",newline="\n") as out:
                json.dump(actual,out,indent=2)
                out.write("\n")
        if actual!=role_audit.read(name):
            raise ValueError("Replayed results changed")
    for group,result in summary(rows,role_audit.read(name)).items():
        print(group,result["n"],result["ids"])
        if group=="housing":
            print("Goods use",result["goods"])


if __name__=="__main__":
    main()
