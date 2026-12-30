"""Compare both production readers on governed edits and earlier labeled sources."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import assistance_review as reader
from tools import closure_field, closure_edits, operator_gate

REPORT = ROOT / "data" / "relations" / "replay.json"
VERSIONS = (reader.predict_closures, reader.predict_relations)
FIELDS = ("passenger", "affected")
BANKS = (("107", "208", "309"), ("05", "07", "09"), ("J24", "Q16", "T34"), ("22C", "26B", "31A"))
# Cases for engineering, including permutations never used to fit weights.
def constructed():
    for bank in BANKS:
        for index, first in enumerate(bank):
            a, b = bank[(index+1) % 3], bank[(index+2) % 3]
            for pre in (True, False):
                one = f"the #{first} lift" if pre else f"lift #{first}"
                two = f"the #{a} and #{b} elevators" if pre else f"elevators #{a} and #{b}"
                for key, text, use, down in (
                    ("offer", f"{one} (north entrance) is out of service. {two} are in service and available for passenger use.", [a,b], [first]),
                    ("reverse", f"Please take {two}. {one} is closed.", [a,b], [first]),
                    ("plural", f"{two} are unavailable. Use {one} to reach floor 15.", [first], [a,b]),
                    ("header", f"OUT OF SERVICE\n{two}\nPlease use {one}.", [first], [a,b]),
                    ("staff", f"Staff only. Use {two}.", [], []),
                    ("negative", f"Do not use {two}.", [], []),
                    ("freight", f"{one} is closed. {two} are available for freight only.", [], [first]),
                    ("inventory", f"{two} are in service. No change to platform 4.", [], []),
                    ("unrelated", f"Use exit 17. {one} is on level 6.", [], []),
                ):
                    yield key, text, sorted(use), sorted(down)


def project(row):
    return [sorted(set(row["model"])), sorted({item["id"] for item in row["affected"]})]


def statistics(rows):
    report = {}
    for i, field in enumerate(FIELDS):
        counts = Counter(n=0, lost=0, gained=0, before_correct=0, before_extra=0, before_missed=0,
                         current_correct=0, current_extra=0, current_missed=0)
        for expected, before, current in rows:
            if expected[i] is None:
                continue
            truth = set(expected[i])
            counts["n"] += 1
            counts["lost"] += len((set(before[i]) - set(current[i])) & truth)
            counts["gained"] += len((set(current[i]) - set(before[i])) & truth)
            for name, ids in (("before", before[i]), ("current", current[i])):
                got = set(ids)
                counts[name+"_correct"] += len(truth & got)
                counts[name+"_extra"] += len(got - truth)
                counts[name+"_missed"] += len(truth - got)
        report[field] = dict(counts)
    return report


def challenge():
    weights = reader.load()
    seen, groups, rows = set(), {}, []
    for key, text, use, closed in constructed():
        if text in seen:
            continue
        seen.add(text)
        inputs = [project(fn(text, weights)) for fn in VERSIONS]
        result = [[use, closed], *inputs]
        group = groups.setdefault(key, Counter(cases=0, before=0, current=0))
        group.update(cases=1, before=int(inputs[0]==result[0]), current=int(inputs[1]==result[0]))
        rows.append(result)
    return dict(by_form=groups, links=statistics(rows))


def archive(folder):
    texts, _ = closure_edits.earlier(folder)
    texts.update(t for _, t in closure_field.p.check.captured(folder, closure_field.FILENAME, closure_field.locked()))
    documents = {hashlib.sha256(t.encode()).hexdigest():t for t in texts}
    return documents


def labels():
    registry = {}
    for source in sorted(operator_gate.DATA.glob("*.json")):
        for r in operator_gate.records(json.loads(source.read_bytes())):
            key = r.get("sha256")
            if not isinstance(key, str) or not isinstance(r.get("expected"), list):
                continue
            for i, field in enumerate(("expected", "affected")):
                if field not in r or not isinstance(r[field], list) or not all(isinstance(v, str) for v in r[field]):
                    continue
                values = sorted(set(r[field]))
                result = registry.setdefault(key, [None, None])
                if result[i] is not None and result[i] != values:
                    raise ValueError("Inconsistent labels for "+key)
                result[i] = values
    return registry


def replay(folder):
    docs, weights = archive(folder), reader.load()
    pairs = {}
    for key, text in sorted(docs.items()):
        before, now = (fn(text, weights) for fn in VERSIONS)
        # Keep each old access condition and movement, not just equipment scores.
        for field in ("support", "steps", "condition_spans", "work_windows", "lift_ranges"):
            if before.get(field) != now.get(field):
                raise ValueError("Check contextual evidence "+field+" "+key)
        pairs[key] = [project(before), project(now)]
    return pairs


def check(rows):
    known = labels()
    if len(rows) != 1403 or not all(isinstance(k, str) and len(k)==64 for k in rows):
        raise ValueError("Incomplete archive")
    paired = [[known[k], old, new] for k, (old, new) in rows.items() if k in known]
    result = statistics(paired)
    if result["passenger"]["n"] != 1185 or result["affected"]["n"] != 657:
        raise ValueError("Label coverage differs")
    if any(v["lost"] for v in result.values()):
        raise ValueError("Previously correct link missing")
    return result



def editing_retest(folder):
    """These 15 failures and controls are now development cases. Never rescore as new."""
    from notice_demo import inspect
    rows = closure_field.locked()
    texts = dict(closure_field.p.check.captured(folder, closure_field.FILENAME, rows))
    saved = json.loads(closure_field.RESULTS.read_bytes())
    totals = [Counter(), Counter()]
    weights = reader.load()
    for r in rows:
        key = r["id"]
        t = texts[key]
        for i, fn in enumerate(VERSIONS):
            output = closure_field.w.extract(t, fn(t, weights))
            if not i and output != saved[key]["readings"]["current"]:
                raise ValueError("Frozen endpoint drift")
            counts = closure_field.w.counts(r, output)
            if r["expected"]:
                counts["extra_prompt"] = 0
            totals[i].update(counts)
    print("Locations", [c["exact"] for c in totals], "of", totals[0]["needed"],
          "extra prompts", [c["extra_prompt"] for c in totals])
    outcomes = Counter()
    for key, edits in (
        ("mukilteo", [("Use elevator "+u+".", kind) for u, kind in
                      (("1", "blocked"), ("2", "listed"), ("3", "listed"), ("7", "unlisted"))]),
        ("seattle-east", [("Use the elevators on the east side.", "same_place"),
                          ("Use the elevators on the south side.", "different_place"),
                          ("Use the elevators.", "missing_place")]),
    ):
        for draft, expected in edits:
            result = inspect(texts[key], draft)["prose"]
            label = "blocked" if result["blocked"] else result.get("offer_check")
            if not result["hold"] or label != expected:
                raise ValueError("Check manual review and explanation")
            outcomes[label] += 1
    print("Familiar draft checks", dict(outcomes))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    if args.record and not args.captures:
        cli.error("Supply original passages")
    if args.captures:
        editing_retest(args.captures)
        rows = replay(args.captures)
        check(rows)
        if args.record:
            REPORT.parent.mkdir(exist_ok=True)
            with REPORT.open("x", encoding="utf-8", newline="\n") as f:
                f.write("{\n"+",\n".join(json.dumps(k)+":"+json.dumps(v, separators=(",",":")) for k, v in rows.items())+"\n}\n")
        if rows != json.loads(REPORT.read_bytes()):
            raise ValueError("Historical outputs changed")
    report = challenge()
    if len(report["by_form"]) != 9 or any(r["cases"] != 24 or r["current"] != r["cases"] for r in report["by_form"].values()):
        raise ValueError("Check role and layout regressions")
    print("Constructed", report)
    print("Earlier retest", check(json.loads(REPORT.read_bytes())))
