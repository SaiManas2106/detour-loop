"""Replay a frozen extraction and affected-lift substitution experiment."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import unicodedata

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import context_reader
import copy_reader
from tools import sample_swap
from tools.context_eval import metrics
from tools.copy_audit import numeric

DATA = sample_swap.DATA
FIRST = DATA / "swap-first.json"
READERS = {"context": context_reader, "copy": copy_reader}


def read_archive(path, labels):
    group = sample_swap.sample(path, labels["blocked"])
    texts = [row.pop("text") for row in group["rows"]]
    for row,expected in zip(group["rows"],labels["rows"],strict=True):
        row["expected"] = expected["expected"]
    if group != labels:
        raise ValueError("Selected archive records differ from the lock")
    predictions = []
    for row,text in zip(group["rows"],texts,strict=True):
        relevant = set(row["expected"]) | {row["affected"]}
        item = dict(id=row["id"], sha256=row["sha256"],
                    printed=sorted(set(numeric(text)) & relevant))
        for name,model in READERS.items():
            found = model.predict(text,model.load())["model"]
            item[name] = sorted({unicodedata.normalize("NFKC",x) for x in found})
        predictions.append(item)
    return predictions


def drafts(row):
    y = row["expected"]
    if row["affected"] not in y:
        yield False, y
        yield True, [row["affected"], *y[1:]]


def decisions(rows):
    results = {k:Counter() for k in ("printed",*READERS)}
    for row in rows:
        for changed,values in drafts(row):
            if changed != (set(row["expected"]) != set(values)):
                raise ValueError("Invalid change")
            verdicts = {"printed":"check" if set(values)-set(row["printed"]) else "same"}
            for k in READERS:
                verdicts[k] = copy_reader.compare_ids(row[k],values)["status"]
            for name,status in verdicts.items():
                c = results[name]
                c["changed" if changed else "unchanged"] += 1
                if status=="manual":
                    c["deferred_change" if changed else "deferred_original"] += 1
                elif (status=="check")==changed:
                    c["caught" if changed else "retained"] += 1
                else:
                    c["missed" if changed else "unnecessary"] += 1
    return {k:dict(v) for k,v in results.items()}


def summary(labels, readings):
    all_rows = []
    for y,p in zip(labels["rows"],readings,strict=True):
        if (p["id"],p["sha256"]) != (y["id"],y["sha256"]):
            raise ValueError("Misaligned source")
        if set(p) != {"id","sha256","printed",*READERS}:
            raise ValueError("Invalid prediction")
        all_rows.append({**y,**p})
    if len({r["id"] for r in all_rows}) != labels["counts"]["selected"]:
        raise ValueError("Duplicate or missing reading")
    def score(rows):
        return dict(n=len(rows),positive=sum(bool(r["expected"]) for r in rows),
                    **{k:metrics((set(r["expected"]),set(r[k])) for r in rows)
                       for k in READERS}, editorial=decisions(rows))
    return dict(all=score(all_rows), strict=score([r for r in all_rows if not r["similar_fragments"]]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path)
    parser.add_argument("--record",action="store_true")
    args = parser.parse_args()
    labels = json.loads((DATA/"swap-labels.json").read_bytes())
    if args.record and not args.archive:
        parser.error("Recording requires the archive")
    if args.archive:
        fresh = read_archive(args.archive,labels)
        if args.record:
            with FIRST.open("x",encoding="utf-8",newline="\n") as out:
                json.dump(fresh,out,indent=2)
                out.write("\n")
        if fresh != json.loads(FIRST.read_bytes()):
            raise ValueError("Original readings changed")
    result = summary(labels,json.loads(FIRST.read_bytes()))
    print(json.dumps(result))


if __name__=="__main__":
    main()
