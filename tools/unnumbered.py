"""Audit unnumbered directions separately from explicit equipment recommendations."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import status_reader as baseline
from tools import feed_audit, operator_gate, role_audit
from tools.context_eval import metrics

DATA=ROOT/"data"
FIRST=DATA/"direction-first.json"


def audit():
    history,_=feed_audit.audit()
    lock=role_audit.read("direction-lock")
    for item,y in zip(operator_gate.screen_batch(history,lock["rows"]),lock["rows"],strict=True):
        expected=[] if y["group"]=="operator-outage" else ["outside direct operator outages"]
        if item["review"]!=expected:
            raise ValueError(f"Check exposure of {y['id']}")
    parking=role_audit.read("direction-parking")
    item,=operator_gate.screen_batch(history,[parking])
    if item["review"]!=["outside direct operator outages"]:
        raise ValueError("Check prior exposure of parking notice")
    return history,lock


def sources(lock,folder):
    star=json.loads((folder/"star26.json").read_bytes())
    raw=(folder/"sl26.json").read_bytes()
    sl=json.loads(raw)
    if len(sl)!=lock["sl_records"] or hashlib.sha256(raw).hexdigest()!=lock["sl_sha256"]:
        raise ValueError("SL snapshot changed")
    by_id={f"rennes-{i}":t for i,t in enumerate(star,1)}
    for r in sl:
        if "hiss" in str(r["message_variants"]).casefold():
            entry,=r["message_variants"]
            by_id[str(r["deviation_case_id"])]=entry["header"]+"\n"+entry["details"]
    rows=[]
    for label in lock["rows"]:
        text=by_id.pop(label["id"])
        if (hashlib.sha256(text.encode()).hexdigest()!=label["sha256"]
                or role_audit.fingerprint(dict(text=text))!=label["normalized"]):
            raise ValueError("Different text for "+label["id"])
        rows.append((label["id"], text))
    if by_id:
        raise ValueError("Missing or repeated source")
    return rows


def reading(reader,name,text,weights):
    p=reader.predict(text,weights)
    lines=set()
    for a,b in p["description_spans"]:
        if not (0<=a<b<=len(text)) or not text[a:b].strip() or "\n" in text[a:b]:
            raise ValueError("Invalid source evidence")
        lines.add(text.count("\n",0,a))
    return dict(id=name,ids=sorted(set(p["model"])),lines=sorted(lines),
                n_lines=text.count("\n")+1,spans=p["description_spans"])


def measure(reader,texts):
    weights=reader.load()
    return [reading(reader,k,t,weights) for k,t in texts]


def summary(lock,results):
    seen=set()
    groups={"direct":[],"first":[],"other":[]}
    for y,p in zip(lock["rows"],results,strict=True):
        if (y["id"]!=p["id"] or any(i<0 or i>=p["n_lines"] for i in y["instructions"]+p["lines"])
                or len(p["lines"])>len(p["spans"])):
            raise ValueError("Check line labels and source order")
        if y["group"]!="operator-outage":
            groups["other"].append((y,p))
            continue
        groups["direct"].append((y,p))
        groups.setdefault(y["agency"],[]).append((y,p))
        family=(y["agency"],y["template"])
        if family not in seen:
            seen.add(family)
            groups["first"].append((y,p))
    return {group:dict(n=len(pairs),**{out:metrics((set(y[target]),set(p[out])) for y,p in pairs)
                             for target,out in (("expected","ids"),("instructions","lines"))})
            for group,pairs in groups.items()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",type=Path)
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    _,lock=audit()
    if args.record and not args.captures:
        parser.error("Recording requires local sources")
    if args.captures:
        texts=sources(lock,args.captures)
        first=measure(baseline,texts)
        if args.record:
            with FIRST.open("x",encoding="utf-8",newline="\n") as out:
                json.dump(first,out,indent=2)
                out.write("\n")
        if first!=role_audit.read("direction-first"):
            raise ValueError("Frozen predictions changed")
    for name,row in summary(lock,role_audit.read("direction-first")).items():
        print(name,row)


if __name__=="__main__":
    main()
