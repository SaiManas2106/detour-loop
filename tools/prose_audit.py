"""Evaluate English draft edits independently of the source ID annotations supplied to the scorer."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import passenger_review as frozen
from tools import operator_gate, role_audit, steps_audit

read=role_audit.read
DIGITS=re.compile(r"\b\d+\b")


def audit():
    history,_=steps_audit.audit()
    rows=read("prose-sources")
    for grade,row in zip(operator_gate.screen_batch(history,rows),rows,strict=True):
        if grade["review"]!=row["review"]:
            raise ValueError("Check prior exposure of "+row["id"])
    return history,rows


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def read_passage(t,reader):
    result=reader.predict(t,reader.load())
    fields=("affected","maintenance","goods","warnings","conflicts")
    return dict(ids=result["model"],evidence=result["evidence"],
                **{f:sorted({x["id"] for x in result[f]}) for f in fields})


def passages(folder,reader,rows):
    texts=json.loads((folder/"roles29.json").read_bytes())
    results=[]
    for row,text in zip(rows,texts,strict=True):
        if digest(text)!=row["sha256"] or role_audit.fingerprint(dict(text=text))!=row["normalized"]:
            raise ValueError("Wrong capture for "+row["id"])
        results.append(dict(id=row["id"],**read_passage(text,reader)))
    return results


def cases(exclusions):
    seen=set()
    for cohort in ("real-boston","real-whole","real-recent"):
        for r in read(cohort):
            ids=r["expected"]
            key=str(r["id"])
            lifts=[r["lift"]] if r["lift"] else r.get("facility_ids",[])
            header=r["header"] or ""
            body=r.get("description",r["text"]) or ""
            source=header+"\n"+body
            if not ids:
                reason="no recommendations"
            elif len(lifts)!=1 or not str(lifts[0]).isdecimal():
                reason="identity"
            elif not re.search(r"\bunavailable\b",header,re.I) or str(lifts[0]) not in DIGITS.findall(header):
                reason="heading"
            elif not all(k.isdecimal() and k in DIGITS.findall(body) for k in ids):
                reason="body"
            elif str(lifts[0]) in ids:
                reason="self"
            elif len(source)>1600:
                reason="length"
            elif key in seen:
                reason="repeat"
            else:
                seen.add(key)
                yield key,source,str(lifts[0]),ids
                continue
            exclusions[reason]+=1


def trial(reader,current):
    excluded=Counter()
    details=[]
    templates=set()
    weights=reader.load()
    for key,text,affected,ids in cases(excluded):
        target=ids[0]
        template=" ".join(re.sub(r"\d+","#",text).casefold().split())
        a=reader.predict(text,weights)
        output=dict(id=key,first=template not in templates,expected=sorted(set(ids)),affected=affected)
        templates.add(template)
        for label,sub in (("original",{}),("swapped",{affected:target,target:affected}),
                          ("copied",{target:affected})):
            draft=DIGITS.sub(lambda m:sub.get(m[0],m[0]),text)
            if draft==text and sub or len(draft)>1600:
                raise ValueError("Invalid change")
            b=reader.predict(draft,weights)
            expected=sorted({sub.get(k,k) for k in ids})
            printed=set(DIGITS.findall(text))!=set(DIGITS.findall(draft))
            if label=="swapped" and printed:
                raise ValueError("The swap must preserve every printed number")
            comparison=reader.compare_prose(a,b) if current else None
            output[label]=dict(ids=b["model"],exact=sorted(b["model"])==expected,
                printed=printed,different=set(a["model"])!=set(b["model"]),
                decision=comparison["status"] if comparison else None)
        details.append(output)
    return dict(excluded=dict(excluded),rows=details)


def summary(report):
    groups={}
    for subset in ("all","first"):
        totals=Counter()
        for row in report["rows"]:
            if subset=="first" and not row["first"]:
                continue
            totals["n"]+=1
            for label in ("original","swapped","copied"):
                item=row[label]
                for kind in ("printed","different","exact"):
                    totals[label+"_"+kind]+=int(item[kind])
                if item["decision"]:
                    totals[label+"_"+item["decision"]]+=1
        groups[subset]=dict(totals)
    return groups


def prior_readings(reader,private, *, relabels=None):
    """Keep earlier claims separate. These checks overlap and are never pooled."""
    from tools import status_audit
    count = status_audit.regression(private, reader, relabels=relabels)
    print("Prior readings unchanged", count - len(relabels or {}))
    if relabels:
        print("Verified description role changes", len(relabels))
    if private:
        from tools import cross_agency
        weights=reader.load()
        for group in cross_agency.LOCKS:
            count=links=0
            for key,_,_,text,expected in cross_agency.inputs(group):
                ids=reader.predict(text,weights)["model"]
                if set(ids)!=set(expected) or ids!=frozen.predict(text,weights)["model"]:
                    raise ValueError("Check prior reading "+str(key))
                count+=1
                links+=len(ids)
            print(group,count,"prior cases,",links,"expected recommendations retained")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",type=Path)
    parser.add_argument("--record",action="store_true")
    parser.add_argument("--current",action="store_true")
    args=parser.parse_args()
    _,rows=audit()
    if args.current:
        import prose_review as reader
    else:
        reader=frozen
    name="prose-retest" if args.current else "prose-first"
    if args.record and not args.captures:
        parser.error("Provide the original files")
    tested=trial(reader,args.current)
    if args.captures:
        observed=passages(args.captures,reader,rows)
        if args.record:
            with (ROOT/"data"/(name+".json")).open("x",encoding="utf-8",newline="\n") as out:
                json.dump(dict(readings=observed,edits=tested),out,sort_keys=True,separators=(",",":"))
                out.write("\n")
        if read(name)["readings"]!=observed:
            raise ValueError("Reading changed")
    result=read(name)
    if result["edits"]!=tested:
        raise ValueError("Draft decisions changed")
    for label,p in zip(rows,result["readings"],strict=True):
        if label["id"]!=p["id"] or not set(p["ids"])<=p["evidence"].keys():
            raise ValueError("Untraceable reading")
        print(p["id"],p["ids"],"affected",p["affected"],"works",p["maintenance"])
    if args.current:
        prior_readings(reader,bool(args.captures))
        first=read("prose-first")
        for a,b,y in zip(first["readings"],result["readings"],rows,strict=True):
            if a["id"]!=b["id"] or set(b["ids"])!=set(y["expected"]):
                raise ValueError("Unexpected recommendation for "+y["id"])
            if "listed" in y:
                field="maintenance" if y["group"]=="work-program" else "affected"
                if sorted(y["listed"])!=b[field]:
                    raise ValueError("Unexpected "+field+" IDs for "+y["id"])
        for a,b in zip(first["edits"]["rows"],tested["rows"],strict=True):
            if a["id"]!=b["id"] or not b["original"]["exact"] or b["original"]["decision"]!="same":
                raise ValueError("Original did not reproduce for "+b["id"])
            for label in ("swapped","copied"):
                if not b[label]["exact"] or b[label]["decision"]!="hold":
                    raise ValueError("Check "+label+" draft for "+b["id"])
    print("Excluded",tested["excluded"])
    print(summary(tested))


if __name__=="__main__":
    main()
