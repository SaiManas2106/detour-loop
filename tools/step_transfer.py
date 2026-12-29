"""Ordered movement transfer and a distinct, familiar equipment-ID regression."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import passenger_review
from tools import role_audit, cross_agency


def capture(folder):
    pairs=json.loads((folder/"west28.json").read_bytes())
    outcomes=[]
    weights=passenger_review.load()
    prior={}
    for part in ("dev","test","confirm"):
        for key,_,_,text,_ in cross_agency.inputs(part):
            prior[key]=text
    bodies=[role_audit.norm(t) for t in prior.values()]
    for label,pair in zip(role_audit.read("steps-west"),pairs,strict=True):
        for i,t in enumerate(pair):
            norm=role_audit.norm(t)
            if (hashlib.sha256(t.encode()).hexdigest()!=label["sha256"][i]
                    or role_audit.fingerprint(dict(text=t))!=label["normalized"][i]):
                raise ValueError("Check passage "+label["id"])
            result=passenger_review.predict(t,weights)
            steps=result["steps"]
            outcomes.append(dict(id=label["id"],section=i,
                known=any(norm in p for p in bodies),manual=not steps or steps["manual"],
                moves=[o["move"] for o in steps["moves"]] if steps else [],
                equipment=result["model"]))
    control=[]
    for part in ("dev","test","confirm"):
        for item in role_audit.read("cross-"+part)["details"]:
            t=prior[item["id"]]
            if hashlib.sha256(t.encode()).hexdigest()!=item["sha256"]:
                raise ValueError("Archive record differs")
            control.append(dict(id=item["id"],ids=passenger_review.predict(t,weights)["model"]))
    return dict(passages=outcomes,controls=control)


def score(results):
    groups={k:Counter() for k in ("all","distinct","outside_prior_text")}
    seen=set()
    expected=[(label,i) for label in role_audit.read("steps-west") for i in range(2)]
    for (row,i),p in zip(expected,results["passages"],strict=True):
        if (row["id"],i)!=(p["id"],p["section"]) or p["manual"] and p["moves"]:
            raise ValueError("Unmatched result")
        key=row["normalized"][i]
        target,observed=row["expected"][i],p["moves"]
        matches=sum(a==b for a,b in zip(target,observed))
        for name,c in groups.items():
            if name!="all" and (key in seen or name=="outside_prior_text" and p["known"]):
                continue
            c.update(n=1,exact=int(target==observed),correct=matches,extra=len(observed)-matches,
                     missed=len(target)-matches,manual=int(p["manual"]),extra_ids=len(p["equipment"]))
        seen.add(key)
    controls=Counter()
    sources=[r for k in ("dev","test","confirm") for r in role_audit.read("cross-"+k)["details"]]
    for row,p in zip(sources,results["controls"],strict=True):
        if row["id"]!=p["id"]:
            raise ValueError("Unmatched familiar notice")
        target,observed=set(row["expected"]),set(p["ids"])
        controls.update(n=1,correct=len(target&observed),extra=len(observed-target),
                        missed=len(target-observed),exact=int(target==observed))
    return {k:dict(v) for k,v in {**groups,"known_ids":controls}.items()}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",type=Path)
    parser.add_argument("--record",action="store_true")
    parser.add_argument("--current",action="store_true")
    args=parser.parse_args()
    name="steps-west-retest" if args.current else "steps-west-first"
    if args.record and not args.captures:
        parser.error("Provide the original files")
    if args.captures:
        actual=capture(args.captures)
        if args.record:
            with (ROOT/"data"/(name+".json")).open("x",encoding="utf-8",newline="\n") as out:
                json.dump(actual,out,indent=2)
                out.write("\n")
        if actual!=role_audit.read(name):
            raise ValueError("Predictions changed")
    result=role_audit.read(name)
    if args.current and result["controls"]!=role_audit.read("steps-west-first")["controls"]:
        raise ValueError("Earlier ID predictions changed")
    measured=score(result)
    for group,counts in measured.items():
        print(group,counts)
    if args.current:
        if measured["all"]["exact"]!=20 or measured["all"]["extra_ids"] or measured["known_ids"]["exact"]!=62:
            raise ValueError("Check movement or equipment regression")
    elif measured["all"]["manual"]!=8 or measured["all"]["missed"]!=10:
        raise ValueError("Original movement failures changed")
