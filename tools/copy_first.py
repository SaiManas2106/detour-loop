"""Keep first readings from new sources immutable and separate from any retest."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import location_reader
from tools import role_audit as audit
from tools.context_eval import metrics

VERSIONS = dict(context=audit.context_reader, first=location_reader)


def known():
    from tools.map_study import sources
    rows = [r for batch in sources() for r in batch]
    for name in ("context-development","context-transfer",*audit.SETS,"location-verify"):
        rows.extend(audit.sources(name))
    if len(rows) != 284:
        raise ValueError("Earlier collection changed")
    return rows


def score(labels, readings, keys):
    groups = defaultdict(list)
    top = {}
    if len({r["normalized"] for r in readings}) != len(labels):
        raise ValueError("Repeated passage")
    for r,p in zip(labels,readings,strict=True):
        if r["id"] != p["id"]:
            raise ValueError("Labels and predictions misaligned")
        for group in (r["group"],r["agency"]):
            groups[group].append((r,p))
        top.setdefault((r["agency"],r["template"]),(r,p))
    for r,p in top.values():
        groups["first "+r["group"]].append((r,p))
    return {group:dict(n=len(pairs), **{
        key:metrics((set(r["expected"]),set(p[key]["ids"])) for r,p in pairs)
        for key in keys}) for group,pairs in groups.items()}


def fresh(name="copy-sources"):
    rows = audit.sources(name)
    previous = known()
    if name!="copy-sources":
        previous += audit.sources("copy-sources")
    audit.held_apart(previous,rows)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",action="store_true")
    parser.add_argument("--record",action="store_true")
    args = parser.parse_args()
    name = "copy-first"
    if args.record and not args.captures:
        parser.error("Recording requires captures")
    if args.captures:
        measured = audit.compare(fresh(),VERSIONS)
        if args.record:
            with (audit.DATA/(name+".json")).open("x", encoding="utf-8",newline="\n") as out:
                json.dump(measured,out,indent=2)
                out.write("\n")
        if measured != audit.read(name):
            raise ValueError("Initial output changed")
    labels,readings = audit.read("copy-sources"),audit.read(name)
    for x,p in zip(labels,readings,strict=True):
        print(x["id"],x["expected"],p["context"]["ids"],p["first"]["ids"])
    stats=score(labels,readings,VERSIONS)
    print({k:v["first"] for k,v in stats.items() if k in {r["group"] for r in labels}})


if __name__=="__main__":
    main()
