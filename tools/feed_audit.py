"""Verify the frozen public-feed cohort. Original notices stay local."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import context_reader
import copy_reader
from tools import feed_review, operator_gate
from tools.context_eval import metrics

DATA = ROOT / "data"
FIRST = DATA / "feed-first.json"


def audit():
    prior,_ = operator_gate.audit()
    lock = json.loads((DATA/"feed-labels.json").read_bytes())
    agencies = {r["source"]:r for r in lock["snapshots"]}
    batch = []
    for r in lock["labels"]:
        src = agencies[r["source"]]
        group = "operator-outage" if r["outage"] else "other"
        batch.append(dict(r,group=group,url=src["url"],agency=src["agency"]))
    for label,check in zip(batch,operator_gate.screen_batch(prior,batch),strict=True):
        expected = [] if label["outage"] else ["outside direct operator outages"]
        if check["review"] != expected:
            raise ValueError(f"Check exposure of {label['id']}")
    for source in agencies.values():
        prior.add(source)
    return prior,lock


def measure(lock,directory,reader=copy_reader):
    previous = context_reader.load()
    weights = reader.load()
    inputs, counts = {},{}
    for src in lock["snapshots"]:
        code = src["source"]
        suffix = ".json" if code in ("renfe","septa") else ".pb"
        snap = feed_review.collect(directory/(code+"25"+suffix))
        if any(snap[k]!=src[k] for k in ("sha256","total","timestamp")):
            raise ValueError("Source snapshot changed for "+code)
        counts[code] = snap["unique"]
        for key,texts in snap["selected"].items():
            inputs[code,key] = texts
    items = []
    for r in lock["labels"]:
        texts = inputs.pop((r["source"],r["id"]))
        norm = operator_gate.normalize(texts[0])
        if hashlib.sha256(norm.encode()).hexdigest()!=r["normalized"]:
            raise ValueError("Normalization changed")
        check = feed_review.check(texts,reader,weights)
        for out,text in zip(check["versions"],texts,strict=True):
            out["context"] = sorted(set(context_reader.predict(text,previous)["model"]))
            out["digits"] = sorted(set(re.findall(r"\d+",unicodedata.normalize("NFKC",text))))
        items.append(dict(source=r["source"],id=r["id"],**check))
    if inputs:
        raise ValueError("Unlabeled lift matches")
    return dict(unique=counts,items=items)


def summary(lock,results):
    groups = defaultdict(list)
    families = set()
    compare = []
    for y,p in zip(lock["labels"],results["items"],strict=True):
        v = p["versions"]
        if (p["source"],p["id"])!=(y["source"],y["id"]) or (
                [t["sha256"] for t in v]!=[y["sha256"],*y["variants"]]):
            raise ValueError("Unexpected order or wording")
        if p["scope_changed"] != any(x["scope"]!=v[0]["scope"] for x in v) or (
                p["recommendations_changed"] != any(x["recommended"]!=v[0]["recommended"] for x in v)):
            raise ValueError("Mismatched difference flag")
        if len(v)>1:
            compare.append((y,p))
        groups["all"].append((y,v))
        if y["outage"]:
            groups["outages"].append((y,v))
            groups[y["source"]].append((y,v))
            family = y["source"],y["template"]
            if family not in families:
                families.add(family)
                groups["first_per_family"].append((y,v))
        else:
            groups["unclear"].append((y,v))
    scores = {}
    for key,rows in groups.items():
        scores[key] = dict(n=len(rows))
        for field in ("context","recommended"):
            for name,all_versions in (("primary",False),("union",True)):
                scores[key][field+"_"+name] = metrics(
                    (set(y["expected"]),{i for t in (v if all_versions else v[:1]) for i in t[field]})
                    for y,v in rows)
    decisions = {}
    for method in ("first","all","digits","scope"):
        pairs = []
        for gold,p in compare:
            v = p["versions"]
            flag = {"first":False,"all":True,"scope":p["scope_changed"],
                    "digits":any(t["digits"]!=v[0]["digits"] for t in v)}[method]
            pairs.append((gold["scope_mismatch"],flag))
        decisions[method] = dict(n=len(pairs),caught=sum(y and p for y,p in pairs),
                                 missed=sum(y and not p for y,p in pairs),
                                 unnecessary=sum(p and not y for y,p in pairs))
    return dict(groups=scores,decisions=decisions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",type=Path)
    parser.add_argument("--record",action="store_true")
    args = parser.parse_args()
    _,lock = audit()
    if args.record and not args.captures:
        parser.error("Recording requires the source directory")
    if args.captures:
        result = measure(lock,args.captures)
        if args.record:
            with FIRST.open("x",encoding="utf-8",newline="\n") as out:
                json.dump(result,out,indent=2)
                out.write("\n")
        if result!=json.loads(FIRST.read_bytes()):
            raise ValueError("First output changed")
    scores = summary(lock,json.loads(FIRST.read_bytes()))
    for key,s in scores["groups"].items():
        print(key,s["n"],s["recommended_primary"],"extra across entries",s["recommended_union"]["extra"])
    print(scores["decisions"])


if __name__=="__main__":
    main()
