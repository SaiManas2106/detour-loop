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


def repeat(captures):
    original = audit.read("role-results")
    results = {}
    if captures:
        audit.historical(VERSIONS)
    for name in audit.SETS:
        labels = audit.read(name)
        if captures:
            readings = [review(x) for x in audit.sources(name)]
        else:
            readings = audit.read("role-retest")[name]["retest"]
        rows = [dict(x,current=y) for x,y in zip(original[name]["rows"],readings,strict=True)]
        for label,row in zip(labels,rows,strict=True):
            for field in ("ids","labels","descriptions"):
                expected = set(label["expected" if field=="ids" else "mapLabels"])
                for version in ("before","first"):
                    def correct(key):
                        v = row[key][field]
                        return ({1} if v and label["direction"] else set()) if field=="descriptions" else set(v)&expected
                    if correct(version)-correct("current"):
                        raise ValueError("Earlier correct evidence lost")
        scores = audit.summarize(labels,rows,VERSIONS)
        results[name] = dict(retest=readings,all=scores["all"]["current"],
                             operators=scores["operators"]["current"])
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures",action="store_true")
    parser.add_argument("--record",action="store_true")
    args = parser.parse_args()
    if args.record and not args.captures:
        parser.error("Recording requires original texts")
    results = repeat(args.captures)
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
