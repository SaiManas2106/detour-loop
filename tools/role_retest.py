"""Repeat known cases after repairs. Never overwrite first agency readings."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

import location_reader as current
from tools import role_audit as audit

VERSIONS = {**audit.VERSIONS, "current":current}


def review(row):
    t = row["text"]
    p = current.predict(t,audit.WEIGHTS)
    result = audit.predict(current,t)
    if not all(0 <= a < b <= len(t) for a,b in result["descriptions"]):
        raise ValueError("Invalid description highlight")
    result["places"] = [dict(key=x["key"],kind=x["kind"],span=x["span"]) for x in p["places"]]
    result["updates"] = p["update_spans"]
    return result


def confirmation(captures, record, known):
    name = "location-verify"
    original = audit.read(name+"-first")
    versions = {"before":audit.context_reader, "current":current}
    labels = audit.read(name)
    audit.summarize(labels,original,versions)
    if captures:
        rows = audit.sources(name)
        audit.held_apart(known,rows)
        class Initial:
            @staticmethod
            def predict(text, weights):
                return current.predict(text,weights,expand_units=False)
        if audit.compare(rows,dict(versions,current=Initial)) != original:
            raise ValueError("Initial confirmation changed")
        revised = audit.compare(rows,versions)
        if record:
            with (audit.DATA/(name+"-retest.json")).open("x", encoding="utf-8",newline="\n") as f:
                json.dump(revised,f,indent=2)
                f.write("\n")
        if revised != audit.read(name+"-retest"):
            raise ValueError("Unexpected change to confirmation retest")
    else:
        revised = audit.read(name+"-retest")
    audit.summarize(labels,revised,versions)
    for x,p,q in zip(labels,original,revised,strict=True):
        if p["normalized"] != q["normalized"] or p["before"] != q["before"]:
            raise ValueError("Different confirmation rows")
        if (set(x["expected"]) & set(p["current"]["ids"])) - set(q["current"]["ids"]):
            raise ValueError("Lost a correct reference on retest")
        print(x["agency"],x["kind"],p["current"]["ids"],q["current"]["ids"])


def retained(label,row,field,version):
    data = row[version][field]
    if field == "descriptions":
        return {1} if data and label["direction"] else set()
    expected = label["expected" if field=="ids" else "mapLabels"]
    return set(data) & set(expected)


def repeat(captures, record_confirmation=False):
    original = audit.read("role-results")
    results = {}
    earlier = audit.historical(VERSIONS) if captures else []
    if captures:
        earlier.extend(x for name in audit.SETS for x in audit.sources(name))
    confirmation(captures,record_confirmation,earlier)
    for name in audit.SETS:
        labels = audit.read(name)
        if captures:
            readings = [review(x) for x in audit.sources(name)]
        else:
            readings = audit.read("role-retest")[name]["retest"]
        rows = [dict(x,current=y) for x,y in zip(original[name]["rows"],readings,strict=True)]
        for label,row in zip(labels,rows,strict=True):
            for field in ("ids","labels","descriptions"):
                after = retained(label,row,field,"current")
                for version in ("before","first"):
                    if retained(label,row,field,version)-after:
                        raise ValueError("Earlier correct evidence lost")
        scores = audit.summarize(labels,rows,VERSIONS)
        results[name] = dict(retest=readings,all=scores["all"]["current"],
                             operators=scores["operators"]["current"])
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",action="store_true")
    parser.add_argument("--record",action="store_true")
    parser.add_argument("--record-confirmation",action="store_true")
    args = parser.parse_args()
    if (args.record or args.record_confirmation) and not args.captures:
        parser.error("Recording requires original texts")
    results = repeat(args.captures,args.record_confirmation)
    if audit.context_eval.known(current) != audit.read("context-known"):
        raise ValueError("Familiar text changed")
    if audit.warning_check.run(current,list(audit.warning_check.cases()))[0] != (48,0,0):
        raise ValueError("Warning regression")
    results["stress"] = audit.stress({"current":current})["current"]
    if args.record:
        with (audit.DATA/"role-retest.json").open("x", encoding="utf-8",newline="\n") as f:
            json.dump(results,f,indent=2)
            f.write("\n")
    if audit.read("role-retest") != results:
        raise ValueError("Retest changed")
    for name in audit.SETS:
        result = results[name]["all"]
        print(name, "extra IDs",result["ids"]["extra"],"description matches",result["descriptions"]["correct"])
    print("Known retest",results["stress"]["exact"],"exact stress cases")


if __name__ == "__main__":
    main()
