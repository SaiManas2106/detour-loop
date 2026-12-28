"""Score lifts per article and check that each travel direction keeps its own sequence."""
import argparse
import hashlib
from html import unescape
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import access_reader as revised
import service_reader as baseline
from tools import direction_retest, operator_gate, role_audit, status_audit, unnumbered
from tools.context_eval import metrics


def audit():
    history,_=unnumbered.audit()
    rows=role_audit.read("direction-metro")["rows"]
    for item,y in zip(operator_gate.screen_batch(history,rows),rows,strict=True):
        expected=[] if y["group"]=="operator-outage" else ["outside direct operator outages"]
        if item["review"]!=expected:
            raise ValueError(f"Check exposure of {y['id']}")
    return history,rows


def article(raw):
    html=raw.decode("utf-8").split('<div class="post_content">',1)[1].split('<!-- //Post Content -->',1)[0]
    blocks=re.findall(r"<(p|li)\b[^>]*>(.*?)</\1>",html,re.S)
    values=[unescape(re.sub(r"<[^>]*>","",line)).strip() for _,line in blocks]
    return "\n".join(s for s in values if s)


def measure(reader,rows,folder):
    out=[]
    weights=reader.load()
    for i,y in enumerate(rows):
        t=article((folder/f"amt26-{i}.html").read_bytes())
        if hashlib.sha256(t.encode()).hexdigest()!=y["sha256"] or role_audit.fingerprint(dict(text=t))!=y["normalized"]:
            raise ValueError("Check original article for "+y["id"])
        r=reader.predict(t,weights)
        paths=[dict(line=t.count("\n",0,p["span"][0]),ids=p["ids"]) for p in r.get("paths",[])]
        hold=reader.compare(r,r["model"])["hold"]
        out.append(dict(id=y["id"],ids=r["model"],evidence=r["evidence"],paths=paths,
                        affected=sorted({m["id"] for m in r["affected"]}),
                        assisted=r.get("assisted",[]),hold=hold))
    return out


def summary(rows,readings):
    groups={"direct":[],"first":[],"other":[]}
    seen=set()
    for y,p in zip(rows,readings,strict=True):
        if y["id"]!=p["id"] or sorted(p["ids"])!=sorted(p["evidence"]):
            raise ValueError("Check prediction order and evidence")
        if y["group"]!="operator-outage":
            groups["other"].append((y,p))
            continue
        groups["direct"].append((y,p))
        key=y["agency"],y["template"]
        if key not in seen:
            groups["first"].append((y,p))
            seen.add(key)
    out={}
    for k,pairs in groups.items():
        stats=dict(n=len(pairs))
        for name in ("ids","affected","assisted","paths"):
            def values(row,want):
                if name=="paths":
                    return {(v["line"],tuple(v["ids"])) for v in row[name]}
                return set(row["expected" if want and name=="ids" else name])
            stats[name]=metrics((values(y,True),values(p,False)) for y,p in pairs)
        stats["holds_on_restricted"]=sum(int(p["hold"]) for y,p in pairs if y["assisted"])
        out[k]=stats
    return out


def stress(rows,folder):
    """Change names and all standalone single digits, including confusable platform numbers."""
    from itertools import permutations
    weights=revised.load()
    tested=0
    for i,y in enumerate(rows):
        if y["group"]!="operator-outage":
            continue
        text=article((folder/f"amt26-{i}.html").read_bytes())
        if hashlib.sha256(text.encode()).hexdigest()!=y["sha256"]:
            raise ValueError("Check original article for "+y["id"])
        masked=re.sub(r"\b(?:Brignole|Brin|Dinegro|AMT)\b",lambda m:{
            "Brignole":"Valle","Brin":"Parco","Dinegro":"Porto","AMT":"Operatore"
        }[m[0]],text)
        for perm in permutations(("08","17","503","68")):
            table=dict(zip("1234",perm,strict=True))
            variant=re.sub(r"(?<!\d)[1-4](?!\d)",lambda m:table[m[0]],masked)
            result=revised.predict(variant,weights)
            path=[(variant.count("\n",0,p["span"][0]),p["ids"]) for p in result["paths"]]
            expected=[(p["line"],[table[j] for j in p["ids"]]) for p in y["paths"]]
            if (path!=expected or result["model"]!=sorted(table[j] for j in y["expected"])
                    or result["assisted"]!=sorted(table[j] for j in y["assisted"])
                    or {m["id"] for m in result["affected"]}!={table[j] for j in y["affected"]}
                    or any(variant[a:b]!=key for key,(a,b) in result["evidence"].items())
                    or (y["assisted"] and not revised.compare(result,result["model"])["hold"])):
                raise ValueError("Changed roles or evidence after renumbering "+y["id"])
            tested+=1
    return tested


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",type=Path)
    parser.add_argument("--record",action="store_true")
    parser.add_argument("--current",action="store_true",help="Report development retests separately")
    args=parser.parse_args()
    _,rows=audit()
    if args.record and not args.captures:
        parser.error("Provide the original files")
    name="direction-metro-retest" if args.current else "direction-metro-first"
    if args.current:
        print("Earlier unchanged readings",status_audit.regression(bool(args.captures),revised))
        if args.captures:
            print("Renumbered and renamed controls",stress(rows,args.captures))
            other=role_audit.read("direction-parking")
            earlier=direction_retest.reread(unnumbered.audit()[1],other,args.captures,revised)
            if earlier!=role_audit.read("direction-retest"):
                raise ValueError("Earlier direction readings changed")
    if args.captures:
        actual=measure(revised if args.current else baseline,rows,args.captures)
        if args.record:
            with (ROOT/"data"/(name+".json")).open("x",encoding="utf-8",newline="\n") as out:
                json.dump(actual,out,indent=2)
                out.write("\n")
        if actual!=role_audit.read(name):
            raise ValueError("Replayed results changed")
    results=role_audit.read(name)
    if args.current:
        first=role_audit.read("direction-metro-first")
        for y,before,after in zip(rows,first,results,strict=True):
            for target,out in (("expected","ids"),("affected","affected"),("paths","paths"),("assisted","assisted")):
                if any(x in y[target] and x not in after[out] for x in before[out]):
                    raise ValueError("Lost a correct "+out+" entry")
                if sorted(after[out],key=str)!=sorted(y[target],key=str):
                    raise ValueError("Check retest "+out+" for "+y["id"])
            if (y["assisted"] or y["paths"]) and not after["hold"]:
                raise ValueError("A matching list must not release restricted advice")
    for group,result in summary(rows,results).items():
        print(group,result["n"],result["ids"])
        if group=="direct":
            print({k:v for k,v in result.items() if k not in ("ids","n")})


if __name__=="__main__":
    main()
