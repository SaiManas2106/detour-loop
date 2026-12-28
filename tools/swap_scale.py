"""Stress one simulated draft error on real 2023–25 alerts. Source data provided by MassDOT."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import copy_reader
import status_reader
from tools import sample_swap as sample

RESULT = sample.DATA / "swap-scale.json"
LIFT = re.compile(r"\belevators?\s*#?\s*(\d+)\b",re.I)
CLOSED = re.compile(r"\b(?:unavailable|out of service|closed)\b",re.I)
NEGATED = re.compile(r"\b(?:not|no longer|reopened?|available|restored|back in service)\b",re.I)


def classify(result):
    if result.get("hold"):
        return "hold"
    return result["status"]


def reference_bodies():
    """Previously labeled body only. Do not normalize the wording or transfer across numbers."""
    from tools import update_readings
    labels = {}
    for key in ("real-boston","real-whole","real-network","real-recent"):
        for r in update_readings.read(key):
            text = r.get("description",r["text"])
            if text and text.strip():
                labels.setdefault(text,set()).add(tuple(sorted(set(r["expected"]))))
    return {t:next(iter(choices)) for t,choices in labels.items() if len(choices)==1}


def control(rows,omitted):
    def scores(items):
        results = dict(n=len(items))
        for model in ("before","after"):
            results[model] = dict(
                unchanged=dict(Counter(r[model+"_correct"] for r in items)),
                inserted=dict(Counter(r[model] for r in items)))
        return results
    unique = {}
    for row in rows:
        unique.setdefault(row["exact"],row)
    return dict(digest=sample.digest(json.dumps(rows,sort_keys=True)),excluded=dict(omitted),
                all=scores(rows),first_body=scores(list(unique.values())))


def verify_control(stats,scale):
    if stats["all"]["n"]+sum(stats["excluded"].values())!=scale["all"]["n"]:
        raise ValueError("Incomplete paired control")
    for group in ("first_body","all"):
        s=stats[group]
        if not 0<s["n"]<=stats["all"]["n"]:
            raise ValueError("Invalid pair count")
        for model in ("before","after"):
            for name in ("unchanged","inserted"):
                if sum(s[model][name].values())!=s["n"]:
                    raise ValueError("Missing controls")


CONTROL = sample.DATA / "swap-paired.json"


def measure(path):
    import duckdb
    from tools.sample_whole import join, key
    from tools import update_readings
    # Checks archive digest and excludes all previous item-level examples.
    update_readings.material(path)
    prior = set(update_readings.read("swap-confirm")["blocked"])
    prior.update(r["id"] for r in update_readings.read("swap-confirm")["rows"])
    with duckdb.connect(":memory:",config={"autoload_known_extensions":False,
                                           "autoinstall_known_extensions":False}) as db:
        raw = db.execute(sample.QUERY,dict(file=str(path.resolve()),start=1672531200,
                                           stop=1767225600)).fetchall()
    versions = Counter((r[0],r[1]) for r in raw)
    seen = set()
    rows = []
    controls,omitted = [],Counter()
    known = reference_bodies()
    cached = {}
    weights = status_reader.load()
    for k,at,title,body,lifts in raw:
        if k in seen or len(lifts)!=1 or versions[k,at]!=1:
            continue
        if not title or LIFT.findall(title)!=lifts or not CLOSED.search(title) or NEGATED.search(title):
            continue
        seen.add(k)
        draft = [lifts[0]]
        text = join(title,body)
        if text not in cached:
            before = copy_reader.predict(text,weights)
            after = status_reader.predict(text,weights)
            cached[text] = before,after
        before,after = cached[text]
        first = copy_reader.compare_ids(before["model"],draft)
        first["hold"] = bool(before["conflicts"] or before["update_spans"])
        revised = status_reader.compare(after,draft)
        rows.append(dict(id=str(k),at=at,sha256=sample.digest(text),body=sample.digest(key(body)),
                         prior=str(k) in prior,before=classify(first),after=classify(revised),
                         original_conflict=lifts[0] in before["model"],
                         revised_conflict=lifts[0] in after["model"],
                         explicit=bool(revised["affected"])))
        y = known.get(body)
        if not y or not all(i.isdecimal() for i in y):
            omitted["no_exact_numeric_reference"]+=1
        elif lifts[0] in y:
            omitted["conflict"]+=1
        else:
            good = copy_reader.compare_ids(before["model"],y)
            good["hold"] = first["hold"]
            controls.append(dict(id=str(k),exact=sample.digest(body),
                                 before=classify(first),after=classify(revised),
                                 before_correct=classify(good),after_correct=classify(status_reader.compare(after,y))))
    def score(items):
        return dict(n=len(items),unique_texts=len({r["sha256"] for r in items}),
                    distinct_bodies=len({r["body"] for r in items}),
                    before=dict(Counter(r["before"] for r in items)),
                    after=dict(Counter(r["after"] for r in items)),
                    explicit=sum(r["explicit"] for r in items),
                    original_conflict=sum(r["original_conflict"] for r in items),
                    revised_conflict=sum(r["revised_conflict"] for r in items),
                    newly_unflagged=sum(r["before"] in ("check","hold") and
                                        r["after"] not in ("check","hold") for r in items))
    distinct = {}
    for r in rows:
        distinct.setdefault(r["body"],r)
    scale = dict(digest=sample.digest(json.dumps(rows,sort_keys=True)),all=score(rows),
                other_ids=score([r for r in rows if not r["prior"]]),
                first_body=score(list(distinct.values())),
                unresolved=[r["id"] for r in rows if r["after"] not in ("check","hold")])
    return scale, control(controls,omitted)


def verify(scores):
    for group in ("all","other_ids","first_body"):
        s=scores[group]
        if (not 0<s["distinct_bodies"]<=s["unique_texts"]<=s["n"] or
                not 0<=s["explicit"]<=s["n"] or s["newly_unflagged"]):
            raise ValueError("Check scale counts or newly missed drafts")
        for model in ("before","after"):
            if sum(s[model].values())!=s["n"] or set(s[model])-{"same","manual","check","hold"}:
                raise ValueError("Invalid decision totals")
    if len(scores["unresolved"])!=sum(scores["all"]["after"].get(k,0) for k in ("manual","same")):
        raise ValueError("Missing undecided items")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path)
    args = parser.parse_args()
    if args.archive:
        fresh,paired = measure(args.archive)
        if fresh!=json.loads(RESULT.read_bytes()):
            raise ValueError("Scale cohort changed")
        if paired!=json.loads(CONTROL.read_bytes()):
            raise ValueError("Control cohort changed")
    scores = json.loads(RESULT.read_bytes())
    print(scores["all"])
    verify(scores)
    paired = json.loads(CONTROL.read_bytes())
    verify_control(paired,scores)
    print(paired)


if __name__=="__main__":
    main()
