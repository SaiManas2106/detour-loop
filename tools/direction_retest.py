"""Compare frozen first reads with development retests. No participant inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import service_reader as revised
from tools import feed_audit, role_audit, status_audit, unnumbered
from tools.context_eval import metrics

RETEST=ROOT/"data"/"direction-retest.json"


def parking(reader,record,folder):
    raw=(folder/"ichinoya26.txt").read_bytes()
    text=raw.decode("utf-8")
    if (hashlib.sha256(raw).hexdigest()!=record["sha256"]
            or role_audit.fingerprint(dict(text=text))!=record["normalized"]):
        raise ValueError("Check parking source")
    p=reader.predict(text,reader.load())
    match=reader.compare(p,record["expected"])
    swap=reader.compare(p,record["affected"])
    result=dict(id=record["id"],sha256=record["sha256"],ids=p["model"],evidence=p["evidence"],
                matches=match["status"],reversed=swap["status"])
    if "maintenance" in p:
        result.update(work=p["maintenance"],match_hold=match["hold"],swap_hold=swap["hold"])
    return result


def reread(lock,other,folder,reader=revised):
    cases=unnumbered.sources(lock,folder)
    if (unnumbered.measure(unnumbered.baseline,cases)!=role_audit.read("direction-first") or
            parking(unnumbered.baseline,other,folder)!=role_audit.read("direction-parking-first")):
        raise ValueError("First readings changed")
    if feed_audit.measure(feed_audit.audit()[1],folder,reader)!=role_audit.read("feed-first"):
        raise ValueError("Earlier feed readings changed")
    return dict(passages=unnumbered.measure(reader,cases),parking=parking(reader,other,folder))


def compare(lock,other,data):
    first=role_audit.read("direction-first")
    before=unnumbered.summary(lock,first)
    after=unnumbered.summary(lock,data["passages"])
    for y,p,q in zip(lock["rows"],first,data["passages"],strict=True):
        if p["n_lines"]!=q["n_lines"]:
            raise ValueError("Changed line count")
        for target,out in (("expected","ids"),("instructions","lines")):
            truth=set(y[target])
            if (truth & set(p[out]))-set(q[out]) or set(q[out])-truth-set(p[out]):
                raise ValueError("Lost a correct hit or added a false hit in "+y["id"])
    prev=role_audit.read("direction-parking-first")
    curr=data["parking"]
    for row in (prev,curr):
        if (row["id"]!=other["id"] or row["sha256"]!=other["sha256"]
                or sorted(row["evidence"])!=sorted(row["ids"])):
            raise ValueError("Parking source or evidence changed")
    if (sorted(curr["ids"])!=sorted(other["expected"])
            or sorted(w["id"] for w in curr["work"])!=sorted(other["affected"])
            or curr["matches"]!="same" or curr["match_hold"]
            or curr["reversed"]!="check" or not curr["swap_hold"]):
        raise ValueError("Check the two draft decisions")
    for group in ("direct","first","other"):
        print(group,after[group]["n"],"unnumbered",before[group]["lines"],"to",after[group]["lines"])
        print(group,"numbered",after[group]["ids"])
    for name,p in (("first",prev),("retest",curr)):
        print("Parking only",name,metrics([(set(other["expected"]),set(p["ids"]))]),
              "matching / reversed",p["matches"],p["reversed"])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",type=Path)
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    if args.record and not args.captures:
        parser.error("Recording requires local sources")
    _,lock=unnumbered.audit()
    other=role_audit.read("direction-parking")
    print("Earlier unchanged readings",status_audit.regression(bool(args.captures),revised))
    if args.captures:
        actual=reread(lock,other,args.captures)
        if args.record:
            with RETEST.open("x",encoding="utf-8",newline="\n") as out:
                json.dump(actual,out,indent=2)
                out.write("\n")
        if actual!=role_audit.read("direction-retest"):
            raise ValueError("Revised readings changed")
    compare(lock,other,role_audit.read("direction-retest"))


if __name__=="__main__":
    main()
