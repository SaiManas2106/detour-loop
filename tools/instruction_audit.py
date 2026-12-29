"""Replay controlled instruction edits on real MassDOT notices without label access in the reader."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import prose_review
from tools import paraphrases,prose_audit

PAIRED=set("""332630 332648 334512 335965 336398 337027 337625
344976 346873 347887 350502 364423 364805 365752
366164 366754 366763 377227 395539 412647 651832 1052589""".split())
CHOICES={"333844","344976","366754"}
INTRO=re.compile(r"(?:^|(?<=\n)|(?<=\. ))(?:If (?:exiting|boarding|entering)|"
                 r"To (?:exit|board|access))\b[^.,\n]{0,88},",re.I)


def sequence(body,expected):
    return [n for n in prose_audit.DIGITS.findall(body) if n in expected]


def edits(key,text,expected):
    title,body=text.split("\n",1)
    first,second=list(dict.fromkeys(sequence(body,expected)))[:2]
    mapping={first:second,second:first}
    def exchange(s):
        return prose_audit.DIGITS.sub(lambda m:mapping.get(m[0],m[0]),s)
    expected_change=None if key=="333148" else key not in CHOICES
    yield "ids",expected_change,title+"\n"+exchange(body)
    yield "wording",False,dict(paraphrases.drafts(text))["both"]
    if key in PAIRED:
        a,b=INTRO.finditer(body)
        if a.start()!=0 or a[0]==b[0]:
            raise ValueError("Check introductions "+key)
        left=body[a.end():b.start()].rstrip()
        right=body[b.end():].rstrip()
        if not left or not right or left==right:
            raise ValueError("Check instructions "+key)
        moved=b[0]+right+"\n"+a[0]+left
        yield "blocks",False,title+"\n"+moved
        yield "introductions",True,title+"\n"+b[0]+left+"\n"+a[0]+right
        yield "combined",expected_change,title+"\n"+exchange(moved)


def trial(compare):
    rows=[]
    weights=prose_review.load()
    observed=set()
    for key,text,affected,ids in prose_audit.cases(Counter()):
        if len(set(ids))<2:
            continue
        observed.add(key)
        source=prose_review.predict(text,weights)
        for label,change,draft in edits(key,text,ids):
            before=prose_audit.DIGITS.findall(text)
            after=prose_audit.DIGITS.findall(draft)
            if draft==text or len(draft)>1600 or set(before)!=set(after) or len(before)!=len(after):
                raise ValueError("Invalid change "+key+" "+label)
            target=prose_review.predict(draft,weights)
            check=compare(text,draft,source,target)
            exact=(check["source"]==check["draft"]==sorted(set(ids)) and
                   check["source_affected"]==check["draft_affected"]==[affected])
            if not check["hold"]:
                raise ValueError("Approval outside the editor")
            rows.append(dict(id=key,kind=label,expected=change,exact=exact,
                             hash=prose_audit.digest(draft),status=check["status"],
                             numeric=sequence(text,ids)!=sequence(draft,ids)))
    if len(observed)!=35 or (PAIRED|CHOICES|{"333148"})-observed:
        raise ValueError("Changed cohort")
    return rows


def summary(rows,method):
    counts=Counter()
    for r in rows:
        flagged=r["numeric"] if method=="numeric" else r["status"] in ("hold","changed")
        manual=method!="numeric" and r["status"]=="manual"
        if r["expected"] is None:
            counts["unclear"]+=1
            continue
        key="change" if r["expected"] else "control"
        counts[key]+=1
        counts[key+("_manual" if manual else "_flagged" if flagged else "_same")]+=1
        counts["inexact"]+=int(not r["exact"])
    return dict(counts)


def previous(text,draft,source,target):
    return prose_review.compare_prose(source,target)


def paired_regression(rows):
    """Run the actual desk on all previous controls, without using labels in the comparison."""
    first=prose_audit.read("instruction-first")
    for before,after in zip(first["rows"],rows,strict=True):
        if any(before[k]!=after[k] for k in before if k!="status"):
            raise ValueError("Different draft, label or extracted role")
    from notice_demo import inspect
    expected_checks={(r["id"],r["kind"]):r["status"] for r in rows}
    for key,text,_,ids in prose_audit.cases(Counter()):
        if len(set(ids))<2:
            continue
        for label,_,draft in edits(key,text,ids):
            route=inspect(text,draft)["prose"]
            if not route or not route["hold"] or route["status"]!=expected_checks[key,label]:
                raise ValueError("Desk comparison differs from audit "+key+" "+label)
    expected=prose_audit.read("prose-retest")["edits"]["rows"]
    count=0
    for row,(key,text,affected,ids) in zip(expected,prose_audit.cases(Counter()),strict=True):
        if key!=row["id"]:
            raise ValueError("Unpaired notice")
        for variant,edit in (("original",{}),("swapped",{affected:ids[0],ids[0]:affected}),
                             ("copied",{ids[0]:affected})):
            draft=prose_audit.DIGITS.sub(lambda m:edit.get(m[0],m[0]),text)
            check=inspect(text,draft)["prose"]
            if not check or not check["hold"] or check["status"]!=row[variant]["decision"]:
                raise ValueError("Prior decision changed "+key+" "+variant)
            count+=1
        for name,draft in paraphrases.drafts(text):
            check=inspect(text,draft)["prose"]
            if not check or check["status"]!="same" or check["draft"]!=sorted(set(ids)):
                raise ValueError("Lost control "+key+" "+name)
            count+=1
    print("Prior desk checks retained",count)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current",action="store_true")
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    if args.current:
        from instruction_review import compare
    else:
        compare=previous
    rows=trial(compare)
    outcome=dict(rows=rows,numeric=summary(rows,"numeric"),desk=summary(rows,"desk"))
    name="instruction-retest" if args.current else "instruction-first"
    if args.record:
        with (ROOT/"data"/(name+".json")).open("x",encoding="utf-8",newline="\n") as f:
            json.dump(outcome,f,sort_keys=True,separators=(",",":"))
            f.write("\n")
    if outcome!=prose_audit.read(name):
        raise ValueError("Draft results changed")
    if args.current:
        paired_regression(rows)
    print("Sequence",outcome["numeric"])
    for kind in sorted({r["kind"] for r in rows}):
        print(kind,summary([r for r in rows if r["kind"]==kind],"desk"))
    print("Desk",outcome["desk"])


if __name__=="__main__":
    main()
