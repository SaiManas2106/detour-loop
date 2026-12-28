"""Recompute the editorial experiment from derived records, without private notices."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
import unicodedata
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

import copy_reader as latest
import instruction_reader as interim
from tools import copy_first, identifier_audit, role_audit as audit
from tools.context_eval import metrics

VERSIONS = {**copy_first.VERSIONS, "revised":interim, "current":latest}
NUM = re.compile(r"(?<![A-Za-z0-9])\d+(?![A-Za-z0-9])")
DIRECT = re.compile("[0-9]+")
READINGS = "copy-decisions"


def numeric(text):
    return list(dict.fromkeys(NUM.findall(unicodedata.normalize("NFKC", text))))


def variants(labels, tokens):
    """Make comparable drafts. Derive corruptions from labels, never predictions."""
    if not labels or not all(DIRECT.fullmatch(x) for x in labels):
        return {}
    first,*other = sorted(set(labels))
    unsupported=next(str(i) for i in range(90,10000) if str(i) not in set(tokens)|set(labels))
    cases={"unchanged":sorted(set(labels)), "omitted":other, "added":sorted([first,*other,unsupported])}
    decoy=next((x for x in tokens if x not in labels),None)
    if decoy is not None:
        cases["substituted"]=sorted([*other,decoy])
    if len(set(map(tuple,cases.values())))!=len(cases):
        raise ValueError("Duplicate variants")
    return cases


def unit_changes(text):
    # Rotate all digits in the whole notice (including floors and dates).
    for offset in (3,7):
        digits="0123456789"
        shift=str.maketrans(digits,digits[offset:]+digits[:offset])
        convert={ord(chr(base+i)):ord(chr(base+(i+offset)%10))
                 for base in (48,65296) for i in range(10)}
        yield text.translate(convert),shift


def measure():
    old=copy_first.known()
    main=audit.sources("copy-sources")
    after=audit.sources("copy-confirm")
    audit.held_apart(old,main)
    audit.held_apart(old+main,after)
    if audit.compare(main,copy_first.VERSIONS)!=audit.read("copy-first"):
        raise ValueError("Original model output changed")
    if audit.compare(after,{**copy_first.VERSIONS,"revised":interim})!=audit.read("copy-confirm-first"):
        raise ValueError("Confirmation output changed")
    records=[]
    for group,rows in [("prior",old),("initial",main),("later",after)]:
        for r in rows:
            text=r["text"]
            tokens=numeric(text)
            y=sorted(set(r["expected"]))
            res={name:reader.predict(text,audit.WEIGHTS) for name,reader in VERSIONS.items()}
            out=res["current"]
            predictions={k:sorted({unicodedata.normalize("NFKC",i) for i in v["model"]})
                         for k,v in res.items()}
            for name in VERSIONS:
                if (set(y)&set(predictions[name]))-set(predictions["current"]):
                    raise ValueError("A correct reference was lost")
            for key in ("places","update_spans","warnings","conflicts"):
                if group=="prior" and out[key]!=res["first"][key]:
                    raise ValueError("Prior review signals changed")
            row=dict(id=r["id"],cohort=group,expected=y,readings=predictions,
                     normalized=audit.fingerprint(r),
                     hold=sorted(c["id"] for c in out["conflicts"]))
            drafts=variants(y,tokens)
            if drafts:
                # Keep only numeric facts required to reconstruct the drafts.
                changed=set(drafts["added"])-set(y)
                added=int(next(iter(changed)))
                relevant={x for draft in drafts.values() for x in draft}
                relevant.update(str(i) for i in range(90,added))
                row.update(drafts=drafts,printed=[t for t in tokens if t in relevant])
            if group!="prior":
                row["track"]=sorted(lead["id"] for lead in out["track_leads"])
                row["rotations"]=[]
                for changed,table in unit_changes(text):
                    if changed==text:
                        continue
                    p=latest.predict(changed,audit.WEIGHTS)
                    row["rotations"].append(dict(expected=sorted(i.translate(table) for i in y),
                                                 actual=sorted(p["model"])))
            records.append(row)
    swaps=0
    for r in old[:249]:
        for table in identifier_audit.TABLES:
            change=identifier_audit.change(r["text"],r["expected"],table)
            if isinstance(change,str):
                continue
            if latest.predict(change[0],audit.WEIGHTS)["model"]!=change[1]:
                raise ValueError("Failed a previous ID change")
            swaps+=1
    if swaps!=116:
        raise ValueError("Missing swap")
    return records


def stats(rows):
    methods=["flag_all","any_number",*VERSIONS]
    tally={key:Counter() for key in methods}
    excluded=Counter()
    for r in rows:
        if not r.get("drafts"):
            excluded["complex" if r["expected"] else "no_positive"]+=1
            continue
        if variants(r["expected"],r["printed"])!=r["drafts"]:
            raise ValueError("Invalid copy")
        for kind,values in r["drafts"].items():
            changed=kind!="unchanged"
            if changed!=(set(values)!=set(r["expected"])):
                raise ValueError("Incorrect decision label")
            for method in methods:
                if method=="flag_all":
                    status="check"
                elif method=="any_number":
                    status="check" if set(values)-set(r["printed"]) else "same"
                else:
                    status=latest.compare_ids(r["readings"][method],values)["status"]
                counts=tally[method]
                counts["total"]+=1
                counts["changed" if changed else "unchanged"]+=1
                if status=="manual":
                    counts["manual"]+=1
                elif (status=="check")==changed:
                    counts["correct"]+=1
                    counts[kind+"_correct"]+=1
                else:
                    counts["missed" if changed else "false_flag"]+=1
    return dict(passages=len(rows),excluded=dict(excluded),
                decisions={k:dict(v) for k,v in tally.items()})


def summary(rows):
    if len({(r["cohort"],r["id"]) for r in rows}) != len(rows):
        raise ValueError("Repeated reading")
    for group,name,pred in (("initial","copy-sources","copy-first"),
                            ("later","copy-confirm","copy-confirm-first")):
        cohort=[r for r in rows if r["cohort"]==group]
        for x,r,p in zip(audit.read(name),cohort,audit.read(pred),strict=True):
            if (r["id"]!=x["id"] or x["expected"]!=r["expected"] or p["normalized"]!=r["normalized"]
                    or r["track"]!=x["by_location"]):
                raise ValueError("Wrong source, labels or indirect evidence")
            for k in ("context","first") if group=="initial" else ("context","first","revised"):
                if r["readings"][k]!=p[k]["ids"]:
                    raise ValueError("First readings were changed")
    groups={g:[r for r in rows if r["cohort"]==g] for g in ("prior","initial","later")}
    if list(map(len,groups.values()))!=[284,7,5]:
        raise ValueError("Incomplete cohorts")
    rot=[s for r in rows for s in r.get("rotations",[])]
    return dict(by_group={k:stats(group) for k,group in groups.items()},
                versions={g:{name:metrics((set(r["expected"]),set(r["readings"][name])) for r in group)
                             for name in VERSIONS} for g,group in groups.items()},
                rotations=dict(n=len(rot),**metrics((set(s["expected"]),set(s["actual"])) for s in rot)),
                conflicts=[r["id"] for r in rows if r["hold"]])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",action="store_true")
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    if args.record and not args.captures:
        parser.error("Recording requires local captures")
    if args.captures:
        rows=measure()
        measured=dict(rows=rows,summary=summary(rows))
        if args.record:
            with (audit.DATA/(READINGS+".json")).open("x", encoding="utf-8",newline="\n") as out:
                out.write('{"rows":[\n'+",\n".join(json.dumps(r,separators=(",",":")) for r in rows))
                out.write('\n],"summary":'+json.dumps(measured["summary"],indent=2)+'}')
                out.write("\n")
        if measured!=audit.read(READINGS):
            raise ValueError("Changed capture results")
    report=audit.read(READINGS)
    result=summary(report["rows"])
    if report["summary"]!=result:
        raise ValueError("Recomputed measures differ")
    stress=audit.stress({"current":latest})["current"]
    if stress["exact"]!=126:
        raise ValueError("Existing role stress cases regressed")
    if len(result["conflicts"])!=4:
        raise ValueError("Conflicting recommendations must be retained for review")
    for group,totals in result["by_group"].items():
        print(group,totals["excluded"], {k: (v.get("correct",0),v["total"],v.get("manual",0))
                                       for k,v in totals["decisions"].items()})
    print("Counterfactual digits",result["rotations"],"source holds",len(result["conflicts"]))


if __name__=="__main__":
    main()
