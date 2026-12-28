"""Reproduce the retest, new Boston selections and unchanged historical review signals."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import copy_reader as base
import status_reader as revised
from tools import copy_first,feed_audit,role_audit as audit,sample_swap,swap_audit
from tools.context_eval import metrics

DATA = sample_swap.DATA
OUT = DATA/"swap-status.json"
COHORTS = dict(initial="swap-labels",confirmation="swap-confirm",early="swap-early")


def evaluate(path):
    results = {}
    weights = revised.load()
    for phase,name in COHORTS.items():
        labels = audit.read(name)
        data = sample_swap.sample(path,labels["blocked"],phase=phase)
        texts = [r.pop("text") for r in data["rows"]]
        for r,y in zip(data["rows"],labels["rows"],strict=True):
            r["expected"] = y["expected"]
        if data!=labels:
            raise ValueError(f"{phase} split changed")
        rows = []
        for r,text in zip(data["rows"],texts,strict=True):
            # Neither reader receives labels, structured equipment or alert IDs.
            before = base.predict(text,weights)
            after = revised.predict(text,weights)
            rows.append(dict(id=r["id"],sha256=r["sha256"],
                             before=before["model"],after=after["model"],
                             was_held=bool(before["conflicts"] or before["update_spans"]),
                             conflict=bool(after["conflicts"]),updated=bool(after["update_spans"]),
                             affected=sorted({x["id"] for x in after["affected"]}),
                             gaps=len(after["spacing_repaired"])))
        results[phase] = rows
    return results


def score(rows,model):
    ids=metrics((set(y["expected"]),set(p[model])) for y,p in rows)
    decisions = Counter()
    for y,p in rows:
        for changed,draft in swap_audit.drafts(y):
            if model=="before":
                result = base.compare_ids(p[model],draft)
                result["hold"] = p["was_held"]
            else:
                view = dict(model=p[model],conflicts=p["conflict"],update_spans=p["updated"],
                            affected=[dict(id=i) for i in p["affected"]])
                result = revised.compare(view,draft)
            if result["hold"] or result["status"]=="check":
                decisions["caught" if changed else "unnecessary"]+=1
            elif result["status"]=="manual":
                decisions["deferred_change" if changed else "deferred_original"]+=1
            else:
                decisions["missed" if changed else "retained"]+=1
    return dict(**ids,decisions=dict(decisions))


def summary(readings):
    groups = {}
    previous = set()
    for phase,name in COHORTS.items():
        labels = audit.read(name)
        pairs = list(zip(labels["rows"],readings[phase],strict=True))
        for y,p in pairs:
            if (p["id"],p["sha256"])!=(y["id"],y["sha256"]) or y["id"] in previous:
                raise ValueError("Check IDs or source hashes")
            previous.add(y["id"])
            if (set(y["expected"]) & set(p["before"]))-set(p["after"]):
                raise ValueError("Lost a correct reference")
        if phase=="initial":
            for (_,p),f in zip(pairs,audit.read("swap-first"),strict=True):
                if (p["id"],p["before"])!=(f["id"],f["copy"]):
                    raise ValueError("First output changed")
        groups[phase]=pairs
    groups["confirmation_combined"] = groups["confirmation"]+groups["early"]
    result = {}
    for group,items in groups.items():
        for strict in (False,True):
            rows=[r for r in items if not strict or not r[0]["similar_fragments"]]
            result[group+("_strict" if strict else "")] = dict(
                n=len(rows),before=score(rows,"before"),after=score(rows,"after"))
    return result


def regression(private=False,reader=revised):
    weights = reader.load()
    old = [r for s in ("real-boston","real-whole","real-recent","real-network") for r in audit.read(s)]
    if private:
        old += copy_first.known()+audit.sources("copy-sources")+audit.sources("copy-confirm")
    signals = ("model","description_spans","warnings","conflicts","track_leads","places",
               "map_leads","update_spans")
    for r in old:
        a = base.predict(r["text"],weights)
        b = reader.predict(r["text"],weights)
        if any(a[k]!=b[k] for k in signals):
            raise ValueError("Earlier output changed for "+str(r["id"]))
    return len(old)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path)
    parser.add_argument("--captures",type=Path)
    args = parser.parse_args()
    if args.archive:
        fresh = evaluate(args.archive)
        if fresh!=audit.read("swap-status"):
            raise ValueError("Revised readings changed")
    if args.captures:
        _,lock = feed_audit.audit()
        if feed_audit.measure(lock,args.captures,revised)!=audit.read("feed-first"):
            raise ValueError("Feed readings changed")
    print("Earlier unchanged readings",regression(bool(args.captures)))
    for group,r in summary(audit.read("swap-status")).items():
        print(group, r["n"], r["after"])


if __name__=="__main__":
    main()
