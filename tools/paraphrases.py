"""Stress test role preservation on harmless rewordings of familiar Boston alerts."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import prose_review
from tools.prose_audit import DIGITS,cases,read

NOUN=re.compile(r"\belevator(s?)\b",re.I)
STATE=re.compile(r"\bunavailable\b",re.I)


def drafts(source):
    def noun(text):
        return NOUN.sub(lambda m:"lift"+m[1].lower(),text)
    header,body=source.split("\n",1)
    status=STATE.sub("out of service",header,count=1)+"\n"+body
    for name,draft in (("lift",noun(source)),("status",status),("both",noun(status))):
        if source==draft or DIGITS.findall(source)!=DIGITS.findall(draft) or len(draft)>1600:
            raise ValueError("Invalid control "+name)
        yield name,draft


def assess(reader):
    totals={k:Counter() for k in ("lift","status","both")}
    rows=[]
    weights=reader.load()
    for key,text,affected,ids in cases(Counter()):
        source=reader.predict(text,weights)
        results={}
        for name,draft in drafts(text):
            predicted=reader.predict(draft,weights)
            decision=reader.compare_prose(source,predicted)
            status=decision["status"]
            ok_ids=sorted(set(ids))==decision["draft"]==decision["source"]
            ok_status=[affected]==decision["draft_affected"]==decision["source_affected"]
            exact=ok_ids and ok_status
            totals[name].update(n=1,exact=int(exact),ids=int(ok_ids),outage=int(ok_status),
                                matched=int(status=="same" and exact),manual=int(status=="manual"),
                                false_match=int(status=="same" and not exact),
                                flagged=int(status in ("hold","changed")))
            results[name]=[decision["draft"],decision["draft_affected"],status]
        rows.append(dict(id=key,recommended=sorted(set(ids)),affected=affected,variants=results))
    return dict(rows=rows,summary=totals)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    result=assess(prose_review)
    if args.record:
        with (ROOT/"data"/"paraphrases-first.json").open("x",encoding="utf-8",newline="\n") as f:
            json.dump(result,f,sort_keys=True,separators=(",",":"))
            f.write("\n")
    if result!=read("paraphrases-first"):
        raise ValueError("Control decisions changed")
    print(json.dumps(result["summary"],sort_keys=True))


if __name__=="__main__":
    main()
