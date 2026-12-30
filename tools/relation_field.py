"""Paired first readings, with the frozen operator target separated from diagnostics."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import relation_study as study, wayfinding_check as w

p, gate = w.p, w.gate
LABELS = gate.DATA / "assistance-wayfinding-closure-transfer.json"
RESULTS = gate.DATA / "assistance-wayfinding-closure-transfer-first.json"
FILENAME = "relations-field-20261230.json"
STRESS = gate.DATA / "relations" / "stress.json"
VERSIONS = {"before": p.reader.predict_closures, "current": p.reader.predict_relations}


def locked():
    cases = w.screen(LABELS, (LABELS.name, RESULTS.name), unique_issuers=False)
    if len(cases) != 16 or len({r["id"] for r in cases}) != len(cases):
        raise ValueError("Check locked field cases")
    return cases


def replay(cases, folder):
    prior = set(study.archive(folder).values())
    fresh = list(p.check.captured(folder, FILENAME, cases))
    if w.overlap(fresh, prior):
        raise ValueError("Repeated material")
    return w.analyze(cases, VERSIONS, prior, fresh)


def group(row):
    if row["src"] != "direct":
        return "indexed"
    if not row["review"] and row["group"] == "operator-outage":
        return "new operators"
    return "other direct" if w.cohort(row) == "other" else "known or related"


def ratio(a, b):
    return f"{100 * a/b:.2f}%" if b else "undefined"


def decision(entry):
    """Integer comparison, including the boundary. All earlier successes must survive."""
    tp = entry["current_correct"]
    total, needed = tp + entry["current_extra"], tp + entry["current_missed"]
    if needed == 0 or total == 0:
        return "insufficient evidence"
    if 100 * tp < 95 * total or tp < entry["before_correct"] or entry["lost"]:
        return "miss"
    return "meets sample target"


def summary(name, rows):
    s = study.statistics(rows)
    print(name, len(rows), "passenger", decision(s["passenger"]))
    for field, counts in s.items():
        for v in VERSIONS:
            tp, fp, fn = (counts[v + "_" + f] for f in ("correct", "extra", "missed"))
            print(field, v, tp, fp, fn, ratio(tp, tp+fp), ratio(tp, tp+fn))
        print("lost", counts["lost"], "gained", counts["gained"])
    return s


def verify(cases, packet):
    if list(packet) != [q["id"] for q in cases]:
        raise ValueError("Unexpected group")
    cohorts, by_operator = defaultdict(list), defaultdict(list)
    totals = [Counter() for v in VERSIONS]
    for row in cases:
        item = packet[row["id"]]
        if item["digest"] != row["sha256"] or set(item["readings"]) != VERSIONS.keys():
            raise ValueError("Check readers and source")
        pair = [[row["expected"], row["affected"]]]
        exact = []
        for i, version in enumerate(VERSIONS):
            out = item["readings"][version]
            if any(not 0 <= a < b <= item["length"] for a, b in out["highlights"] + out["places"]):
                raise ValueError("Check source coordinates")
            got = [out["passenger"], out["affected"]]
            if any(ids != sorted(set(ids)) for ids in got):
                raise ValueError("Duplicate or unsorted ID")
            pair.append(got)
            c = w.counts(row, out)
            if row["expected"]:
                c["extra_prompt"] = 0
            totals[i].update(c)
            exact.append(c["exact"])
        cohorts[group(row)].append(pair)
        if group(row) == "new operators":
            by_operator[gate.key(row.get("operator") or row["agency"])].append(pair)
        print(row["id"], "target / old / new", pair, "place", exact)
    for name, rows in cohorts.items():
        summary(name, rows)
    primary = cohorts["new operators"]
    if len(by_operator) < 2:
        print("Insufficient independent operators for omission test")
    else:
        for operator, rows in by_operator.items():
            summary(operator, rows)
            summary("omit "+operator, [r for k, cases in by_operator.items() if k != operator for r in cases])
    print("New operator positives", sum(bool(pair[0][0]) for pair in primary))
    summary("All passages (diagnostic only)", [r for rows in cohorts.values() for r in rows])
    print("Exact locations, needed, extra prompts", [(x["exact"], x["needed"], x["extra_prompt"]) for x in totals])


def stress(versions=VERSIONS):
    config, weights = json.loads(STRESS.read_bytes()), p.reader.load()
    rows, seen = [], set()
    for name, fmt, use, closed in config["layouts"]:
        readings = [set(), set()]
        correct = Counter()
        for codes in config["codes"]:
            for index in range(len(codes)):
                ids = dict(zip("abc", codes[index:]+codes[:index], strict=True))
                inverse = {v: k for k, v in ids.items()}
                text = fmt.format(**ids)
                if text in seen:
                    raise ValueError("Repeated contrast")
                seen.add(text)
                target = [sorted(ids[t] for t in role) for role in (use, closed)]
                pair = [target]
                for i, fn in enumerate(versions.values()):
                    result = study.project(fn(text, weights))
                    pair.append(result)
                    correct[i] += int(result == target)
                    readings[i].add(tuple(tuple(sorted(inverse.get(x, "!"+x) for x in role)) for role in result))
                rows.append(pair)
        print(name, "exact", correct[0], correct[1], "distinct role assignments", *(len(x) for x in readings))
    if len(seen) != 216:
        raise ValueError("Check stress coverage")
    print("Exact both", *(sum(r[0] == r[i] for r in rows) for i in [1, 2]))
    summary("Stress only", rows)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    if args.record and not args.captures:
        cli.error("Use original excerpts to record results")
    cases = locked()
    if args.captures:
        observed = replay(cases, args.captures)
        if args.record:
            with RESULTS.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(observed, out, indent=2)
                out.write("\n")
        if observed != json.loads(RESULTS.read_bytes()):
            raise ValueError("First output changed")
    verify(cases, json.loads(RESULTS.read_bytes()))
    stress()
