"""Paired operator audit. First output is immutable. No original text in the report."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import context_reader
import evidence_reader
from tools import context_eval, role_stress, warning_check

DATA = ROOT / "data"
read = context_eval.read
WEIGHTS = context_reader.load()
VERSIONS = {"before": context_reader, "first": evidence_reader}
SETS = ("location-probe", "location-holdout")


def norm(s):
    return re.sub(r"\W+", "", unicodedata.normalize("NFKC",s).casefold())


def fingerprint(row):
    return hashlib.sha256(norm(row["text"]).encode()).hexdigest()


def sources(name):
    rows = json.loads((ROOT / "artifacts" / (name+".json")).read_bytes())
    for item,label in zip(rows,read(name),strict=True):
        row = item.copy()
        digest = hashlib.sha256(row.pop("text").encode()).hexdigest()
        if dict(row, sha256=digest) != label:
            raise ValueError(f"{name} capture differs from locked label")
    return rows


def held_apart(earlier, fresh):
    domains = {urlparse(x["url"]).hostname for x in earlier if x.get("url")}
    operators = {norm(x["agency"]) for x in earlier}
    digests = {fingerprint(x) for x in earlier}
    for r in fresh:
        digest = fingerprint(r)
        if digest in digests or norm(r["agency"]) in operators or urlparse(r["url"]).hostname in domains:
            raise ValueError("Check prior exposure for "+r["id"])
        digests.add(digest)


def predict(reader,text):
    output = reader.predict(text, WEIGHTS)
    ids = sorted({unicodedata.normalize("NFKC",x) for x in output["model"]})
    return dict(ids=ids, descriptions=output["description_spans"],
                labels=sorted({x["id"] for x in output.get("map_leads", [])}))


def compare(rows, versions):
    scores = []
    for r in rows:
        scores.append(dict(id=r["id"],normalized=fingerprint(r),
                           **{key:predict(model,r["text"]) for key,model in versions.items()}))
    return scores


def summarize(labels, rows, versions):
    if len({r["id"] for r in rows}) != len(rows) or len({r["normalized"] for r in rows}) != len(rows):
        raise ValueError("Repeated record")
    for x, r in zip(labels,rows,strict=True):
        if x["id"] != r["id"]:
            raise ValueError("Out of order")
        for key in versions:
            lost = (set(r["before"]["ids"]) & set(x["expected"])) - set(r[key]["ids"])
            if lost:
                raise ValueError("Lost a correct reference")
    def group(indices):
        stats = {"n":len(indices)}
        for key in versions:
            def pairs(field):
                for i in indices:
                    actual = rows[i][key]
                    wanted = labels[i]
                    if field == "descriptions":
                        yield ({1} if wanted["direction"] else set(), {1} if actual[field] else set())
                    else:
                        yield set(wanted["expected" if field=="ids" else "mapLabels"]), set(actual[field])
            stats[key] = {field:context_eval.metrics(pairs(field))
                          for field in ("ids","descriptions","labels")}
        return stats
    unique = {}
    groups = {}
    for i, x in enumerate(labels):
        unique.setdefault((x["agency"], x["template"]), i)
        groups.setdefault(x["agency"], []).append(i)
    strict = [i for i,x in enumerate(labels) if x["kind"] == "elevator"]
    return dict(all=group(range(len(rows))),operators=group(strict),
                distinct_templates=group([i for i in unique.values() if i in strict]),
                by_source={agency:group(indices) for agency,indices in groups.items()})


def stress(versions):
    result = {}
    for key,reader in versions.items():
        errors = Counter()
        pairs = []
        for family,text,expected in role_stress.cases():
            got = predict(reader,text)["ids"]
            if got != expected:
                errors[family] += 1
            pairs.append((set(expected),set(got)))
        result[key] = dict(n=len(pairs), **context_eval.metrics(pairs),errors=dict(errors))
    return result


def historical(versions=VERSIONS):
    from tools.map_study import sources as old
    earlier = [r for batch in old() for r in batch]
    if len(earlier) != 249:
        raise ValueError("Missing prior examples")
    for name in ("context-development", "context-transfer"):
        earlier.extend(sources(name))
    for reader in list(versions.values())[1:]:
        for r in earlier:
            p = reader.predict(r["text"],WEIGHTS)
            if set(p["model"]) != set(r["expected"]):
                raise ValueError(f"Earlier links changed on {r['id']}")
            if "direction" in r and bool(p["description_spans"]) != r["direction"]:
                raise ValueError(f"Earlier description changed on {r['id']}")
    return earlier


def report(rows_by_set):
    data = {}
    for name,rows in rows_by_set.items():
        data[name] = dict(scores=summarize(read(name),rows,VERSIONS),rows=rows)
    first = [dict(id=r["id"],ids=r["before"]["ids"],descriptions=r["before"]["descriptions"])
             for r in rows_by_set["location-probe"]]
    if first != read("location-probe-first"):
        raise ValueError("The baseline changed")
    data["stress"] = stress(VERSIONS)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", action="store_true")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record and not args.captures:
        parser.error("Recording requires original snapshots")
    if args.captures:
        known = historical()
        probe, withheld = (sources(name) for name in SETS)
        held_apart(known,probe)
        held_apart(known+probe,withheld)
        rows = {name:compare(batch,VERSIONS) for name,batch in zip(SETS,(probe,withheld))}
    else:
        stored = read("role-results")
        rows = {name:stored[name]["rows"] for name in SETS}
    data = report(rows)
    if args.record:
        with (DATA/"role-results.json").open("x", encoding="utf-8",newline="\n") as f:
            json.dump(data,f,indent=2)
            f.write("\n")
    if data != read("role-results"):
        raise ValueError("Audit differs from the original output")
    for name in SETS:
        s = data[name]["scores"]["all"]
        print(name, [(k,s[k]["ids"]["extra"],s[k]["descriptions"]["correct"]) for k in VERSIONS])
    for key,reader in VERSIONS.items():
        if warning_check.run(reader,list(warning_check.cases()))[0] != (48,0,0):
            raise ValueError("Warning regression")
        print(key, data["stress"][key])


if __name__ == "__main__":
    main()
