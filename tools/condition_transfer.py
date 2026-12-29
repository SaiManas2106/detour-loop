"""Verify which source details reach the condition excerpts shown to the editor."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import assistance_review
from tools import operator_gate,prose_audit


def labels():
    prior,_=prose_audit.audit()
    operator_gate.screen_batch(prior,prose_audit.read("assistance-sources"))
    rows=prose_audit.read("assistance-transfer")
    for row,grade in zip(rows,operator_gate.screen_batch(prior,rows),strict=True):
        if row["review"]!=grade["review"] or grade["review"]:
            raise ValueError("Check prior exposure "+row["id"])
    return rows


def topics(text):
    """Match the selected source details, independently of the reader's internal names."""
    normalized=unicodedata.normalize("NFKC",text)
    tests={"device":r"階段昇降機","staff":r"(?:係員|警備員|誘導員).{0,30}(?:声|申し出)",
           "duration":r"20\s*分程度","capacity":r"190\s*kg以下",
           "dimensions":r"74\s*センチ.{0,15}89\s*センチ"}
    return sorted(k for k,rx in tests.items() if re.search(rx,normalized))


def evaluate(folder,rows,reader):
    texts=json.loads((folder/"jp-transfer29.json").read_bytes())
    results=[]
    for text,label in zip(texts,rows,strict=True):
        if (prose_audit.digest(text)!=label["sha256"] or
                prose_audit.role_audit.fingerprint(dict(text=text))!=label["normalized"] or
                topics(text)!=sorted(label["cues"])):
            raise ValueError("Check original "+label["id"])
        result=reader.predict(text,reader.load())
        spans=result["condition_spans"]
        if not all(0<=a<b<=len(text) for a,b in spans):
            raise ValueError("Invalid source evidence")
        excerpt="\n".join(text[a:b] for a,b in spans)
        results.append(dict(id=label["id"],ids=result["model"],visible=topics(excerpt),
                            spans=spans,chars=len(text),shown=sum(b-a for a,b in spans)))
    return results


def validate(labels,results):
    counts=Counter()
    for label,result in zip(labels,results,strict=True):
        if result["id"]!=label["id"] or result["ids"]!=label["expected"]:
            raise ValueError("Check recommendations")
        gold,visible=set(label["cues"]),set(result["visible"])
        counts.update(topics=len(gold),visible=len(gold&visible),extra=len(visible-gold),
                      complete=int(gold==visible),notices=1)
        if not gold and result["spans"]:
            raise ValueError("Unexpected assistance highlight")
        if gold-visible:
            print(label["id"],"missing",sorted(gold-visible))
    return dict(counts)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",type=Path)
    parser.add_argument("--record",action="store_true")
    parser.add_argument("--current",action="store_true")
    args=parser.parse_args()
    rows=labels()
    name="assistance-transfer-retest" if args.current else "assistance-transfer-first"
    if args.record and not args.captures:
        parser.error("Provide source captures")
    if args.captures:
        reader=assistance_review
        if args.current:
            import condition_review as reader
        observed=evaluate(args.captures,rows,reader)
        if args.record:
            with (ROOT/"data"/(name+".json")).open("x",encoding="utf-8",newline="\n") as f:
                json.dump(observed,f,indent=2)
                f.write("\n")
        if observed!=prose_audit.read(name):
            raise ValueError("Changed evidence")
    results=prose_audit.read(name)
    totals=validate(rows,results)
    if args.current:
        for first,now in zip(prose_audit.read("assistance-transfer-first"),results,strict=True):
            if (first["id"]!=now["id"] or set(first["visible"])-set(now["visible"])
                    or totals["visible"]!=totals["topics"] or totals["extra"]):
                raise ValueError("Missing or unexpected evidence")
    print("Transfer",totals)


if __name__=="__main__":
    main()
