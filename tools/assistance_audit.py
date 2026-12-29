"""Replay privately captured Japanese notices and new edits of known US notices."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import instruction_review
import prose_review
from tools import operator_gate,prose_audit,cross_agency

CHOICES={"17337","18790","21221","23191","21249","8547","15231"}
PAIR=re.compile(r"\belevators?[ \t]+(?:number[ \t]+)?\(?([A-Z]*\d+)\b"
                r"(?:[ \t]+or[ \t]+([A-Z]*\d+)\b)?",re.I)


def labels():
    prior,_=prose_audit.audit()
    rows=prose_audit.read("assistance-sources")
    for row,grade in zip(rows,operator_gate.screen_batch(prior,rows),strict=True):
        if row["review"]!=grade["review"]:
            raise ValueError("Check prior exposure "+row["id"])
    return rows


def japanese(folder,reader,rows):
    texts=json.loads((folder/"assistance29.json").read_bytes())
    observed=[]
    weights=reader.load()
    for row,text in zip(rows,texts,strict=True):
        if (prose_audit.digest(text)!=row["sha256"] or
                prose_audit.role_audit.fingerprint(dict(text=text))!=row["normalized"]):
            raise ValueError("Check Japanese capture "+row["id"])
        result=reader.predict(text,weights)
        spans=result["condition_spans"]
        evidence="\n".join(text[a:b] for a,b in spans)
        observed.append(dict(id=row["id"],ids=result["model"],spans=spans,
                             stairlift="階段昇降機" in evidence,
                             staff="係員" in evidence or "誘導員" in evidence,
                             limit="重量" in evidence))
    return observed


def exchange(text,expected):
    tokens=[(m.start(i),m.end(i),m[i]) for m in PAIR.finditer(text)
            for i in (1,2) if m[i] in expected]
    if set(x[2] for x in tokens)!=set(expected):
        raise ValueError("Check source anchors")
    a,b=list(dict.fromkeys(x[2] for x in tokens))[:2]
    draft=text
    for start,end,code in reversed(tokens):
        draft=draft[:start]+{a:b,b:a}.get(code,code)+draft[end:]
    if text==draft or len(draft)>1600:
        raise ValueError("Invalid control or length")
    return draft


def grid(reader=prose_review):
    outcomes=[]
    weights=prose_review.load()
    for group in ("dev","test","confirm"):
        for key,_,_,text,expected in cross_agency.inputs(group):
            if len(expected)<2:
                continue
            changed=exchange(text,expected)
            a=prose_review.predict(text,weights)
            for kind,draft in (("original",text),("exchange",changed)):
                b=prose_review.predict(draft,weights)
                before=prose_review.compare_prose(a,b)
                after=instruction_review.compare(text,draft,a,b)
                if reader!=prose_review:
                    from notice_demo import inspect
                    result=inspect(text,draft)
                    after=result["prose"]
                    if not after or not after["hold"]:
                        raise ValueError("Missing equipment review "+key)
                    if a["steps"] and a["steps"]["manual"]:
                        if not after["movement_review"] or result["movements"]["status"]!="manual":
                            raise ValueError("Lost separate movement warning")
                    exact=sorted(expected)==result["suggested"]==after["draft"]
                else:
                    exact=sorted(expected)==sorted(a["model"])==sorted(b["model"])
                outcomes.append(dict(id=key,group=group,kind=kind,hash=prose_audit.digest(draft),
                    expected=kind=="exchange" and key not in CHOICES,
                    exact=exact,
                    previous=before["status"],current=after["status"],sequence=kind=="exchange"))
    return outcomes


def summarize(rows,method):
    counts=Counter()
    for row in rows:
        k="change" if row["expected"] else "control"
        value=row[method]
        key="flag" if value in ("hold","changed",True) else "manual" if value=="manual" else "same"
        counts[k+"_"+key]+=1
    return dict(counts)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",type=Path)
    parser.add_argument("--record",action="store_true")
    parser.add_argument("--current",action="store_true")
    args=parser.parse_args()
    rows=labels()
    name="assistance-retest" if args.current else "assistance-first"
    if args.record and not args.captures:
        parser.error("Provide the original captures")
    if args.captures:
        reader=prose_review
        if args.current:
            import assistance_review as reader
        outcomes=dict(japan=japanese(args.captures,reader,rows),us=grid(reader))
        if args.current:
            # The contractor instruction now appears in the freight evidence.
            # This expectation belongs to the archive only, never to the reader.
            prose_audit.prior_readings(reader, True, relabels={
                "us11-007": ("dcd41291f137906d40f6ea11e8ee545e6e7ffcb7023d9b5e6ea1b69c2e9f2ea1",
                             1118, 1182, "goods")
            })
            if prose_audit.passages(args.captures,reader,prose_audit.audit()[1])!=prose_audit.read("prose-retest")["readings"]:
                raise ValueError("Lost a multilingual reading")
        if args.record:
            with (ROOT/"data"/(name+".json")).open("x",encoding="utf-8",newline="\n") as f:
                json.dump(outcomes,f,sort_keys=True,separators=(",",":"))
                f.write("\n")
        if outcomes!=prose_audit.read(name):
            raise ValueError("Changed capture results")
    results=prose_audit.read(name)
    for label,row in zip(rows,results["japan"],strict=True):
        if label["id"]!=row["id"] or (args.current and
                (row["ids"]!=label["expected"] or any(label[k]!=row[k] for k in ("staff","stairlift","limit")))):
            raise ValueError("Check Japanese results")
        print(row["id"],row["ids"],row["staff"],row["stairlift"],row["limit"])
    other=results["us"]
    keys={(r["group"],r["id"]) for r in other}
    if len(keys)!=19 or not CHOICES<=set(x[1] for x in keys) or len(other)!=38:
        raise ValueError("Changed US cohort")
    first=prose_audit.read("assistance-first")["us"]
    displayed=prose_audit.read("assistance-visible")
    for r,a,b in zip(other,first,displayed,strict=True):
        if any(r[k]!=a[k] for k in ("group","id","kind","hash","expected","previous","sequence")):
            raise ValueError("Changed assignment test")
        if (any(r[k]!=b[k] for k in ("id","kind","expected")) or
                b["displayed"]!=("manual" if b["has_movement"] else a["current"])):
            raise ValueError("Check prior visible decisions")
        if args.current and (not r["exact"] or r["current"]!=("changed" if r["expected"] else "same")):
            raise ValueError("Check assignment "+r["id"])
    reference={(g,str(r["id"])):r["sha256"] for g in ("dev","test","confirm")
               for r in prose_audit.read("cross-"+g)["details"]}
    for group,key in keys:
        pair={r["kind"]:r for r in other if r["id"]==key and r["group"]==group}
        if (pair["original"]["hash"]!=reference[group,key] or pair["original"]["expected"]
                or pair["exchange"]["expected"]!=(key not in CHOICES)
                or pair["original"]["hash"]==pair["exchange"]["hash"]):
            raise ValueError("Unpaired source "+key)
    print("Sequence",summarize(other,"sequence"))
    print("Initial desk",summarize(displayed,"displayed"))
    print("Revised desk" if args.current else "Initial comparison",
          summarize(other,"current"),"inexact ID sets",sum(not r["exact"] for r in other))


if __name__=="__main__":
    main()
