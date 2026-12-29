"""Paired first readings with strict case-level recall guards and separate lift-outage denominators."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import nordic_access
import passenger_priority
from tools import advice_check
from tools.nordic_check import audit, reader, check, evaluate, template, unseen

NEW = "priority-field-20261229.json"
VERSIONS = (("before", reader.predict_nordic), ("current", reader.predict))
CUES = {"before": nordic_access.cue, "current": passenger_priority.cue}
EARLIER = ("multilingual", "linked", "actions", "advice", "cues", "nordic")


def screen(folder, rows):
    pending = [row for batch in EARLIER[2:] for row in audit.read("assistance-" + batch)]
    _, older = advice_check.previous(folder)
    seen = {template(t) for t in older} | {r["pattern"] for r in pending}
    for r, (_, text) in zip(rows, check.captured(folder, NEW, rows), strict=True):
        if template(text) != r["pattern"] or r["pattern"] in seen:
            raise ValueError("Check capture or template " + r["id"])
        seen.add(r["pattern"])


def observations(rows, captures):
    scores = check.evaluate(rows, captures, VERSIONS)
    cues = {}
    for version, values in scores.items():
        cues[version] = {}
        for result in values:
            key = result["id"]
            text = captures[key]
            cue = CUES[version](text, {"condition_spans": result["conditions"]})
            if cue and (not text[slice(*cue)] or list(nordic_access.keyword(text).span()) != cue):
                raise ValueError("Check literal evidence")
            cues[version][key] = cue
    return dict(scores=scores, prompts=cues)


def measure(rows, readings):
    keys = [r["id"] for r in rows]
    if len(set(keys)) != len(keys):
        raise ValueError("Repeated key")
    flags, totals = {}, {}
    for version in CUES:
        prompts = readings["prompts"][version]
        if set(prompts) != set(keys):
            raise ValueError("Unpaired prompts")
        counts = Counter(positive=0, controls=0, holds=0, false_holds=0, useful_prompts=0,
                         false_prompts=0, caught=0, missed=0, extra=0)
        flags[version] = []
        for row, p in zip(rows, readings["scores"][version], strict=True):
            if row["id"] != p["id"] or type(row["condition"]) is not bool:
                raise ValueError("Mismatched item")
            cue = prompts[row["id"]]
            if cue is not None and (p["conditions"] or not isinstance(cue, list) or len(cue) != 2 or
                                    not all(type(v) is int for v in cue) or not 0 <= cue[0] < cue[1]):
                raise ValueError("Duplicate or invalid prompt")
            need = row["condition"]
            held = bool(p["conditions"]) and p["held"]
            seen = held or cue is not None
            flags[version].append(int(seen and need))
            counts["positive" if need else "controls"] += 1
            if held:
                counts["holds" if need else "false_holds"] += 1
            if cue:
                counts["useful_prompts" if need else "false_prompts"] += 1
            counts["caught"] += seen and need
            counts["missed"] += not seen and need
            counts["extra"] += seen and not need
        totals[version] = dict(counts)
    delta = [y-x for x,y in zip(flags["before"], flags["current"], strict=True)]
    return dict(totals, lost=delta.count(-1), gained=delta.count(1),
                leave_one=[sum(delta)-max(delta), sum(delta)-min(delta)] if len(rows)>1 else None)


def select(rows, readings, predicate):
    indices = [i for i, row in enumerate(rows) if predicate(row)]
    included = [rows[i] for i in indices]
    subset = dict(scores={k: [v[i] for i in indices] for k, v in readings["scores"].items()},
                  prompts={k: {r["id"]: v[r["id"]] for r in included} for k,v in readings["prompts"].items()})
    return included, subset


def guard(rows, readings):
    for old, new in zip(*[readings["scores"][k] for k in CUES], strict=True):
        if any(old[k] != new[k] for k in old if k not in ("conditions", "held")):
            raise ValueError("Changed equipment " + old["id"])
        if (old["held"] and not new["held"]) or any(p not in new["conditions"] for p in old["conditions"]):
            raise ValueError("Removed hold or supporting evidence " + old["id"])
    return measure(rows, readings)


def development(folder):
    totals = {k: Counter() for k in CUES}
    for batch in EARLIER:
        labels = audit.read("assistance-" + batch)
        captures = dict(check.captured(folder, batch + "-field-20261229.json", labels))
        rows = [r for r in labels if unseen(r)]
        result = observations(rows, captures)
        metrics = guard(rows, result)
        if metrics["lost"]:
            raise ValueError("Lost positive referral in " + batch)
        for k in CUES:
            totals[k].update(metrics[k])
        print(batch, metrics["gained"], "additional referrals on positives, zero lost")
    print(json.dumps(totals))


def alternating(rows, scores):
    """Rotating closures can put a car in both roles. Never score a union as a route."""
    for row in rows:
        target, down = set(row["expected"]), set(row["affected"])
        if row["mode"] != "associated" or row["section"] != "related" or not target & down:
            raise ValueError("Check rotating-closure case")
    for name, results in scores.items():
        for r, p in zip(rows, results, strict=True):
            ids = set(p["recommendations"])
            down = set(r["affected"])
            expected = set(r["expected"])
            indicated = {i["id"] for i in p["affected"]}
            if (r["id"] != p["id"] or p["proposals"] != sorted(expected | down)
                    or set(p["warned"]) != indicated & (expected | down)):
                raise ValueError("Check paired evidence")
            print("Related directions", name, r["id"], "IDs present", sorted(ids),
                  "closure warnings", sorted(indicated), "roles overlap", sorted(expected & down),
                  "assignments unverified, excluded from metrics")


def run(folder=None, record=False):
    rows = check.fresh(priority=True)
    for row in rows:
        if row["mode"] == "associated":
            if row["section"] != "related" or row["src"] != "indexed":
                raise ValueError("Never count related material as a new issuer")
        elif not unseen(row) or not (row["src"] == "direct" or
                                     row["mode"] == "bridge" and row["src"] == "reprint"):
            raise ValueError("Check source eligibility")
    for field in ("agency", "pattern", "sha256", "id"):
        if len({r[field] for r in rows}) != len(rows):
            raise ValueError("Repeated source or template")
    title = "assistance-priority-results"
    if folder:
        screen(folder, rows)
        result = observations(rows, dict(check.captured(folder, NEW, rows)))
        if record:
            guard(rows, result)
            with (ROOT / "data" / (title + ".json")).open("x", encoding="utf-8", newline="\n") as out:
                json.dump(result, out, ensure_ascii=False, indent=2)
                out.write("\n")
        if result != audit.read(title):
            raise ValueError("Readings changed")
    result = audit.read(title)
    guard(rows, result)
    for label, fn in (("Norwegian", lambda r: r["mode"] in ("surface", "air")),
                      ("Surface", lambda r: r["mode"] == "surface"),
                      ("Transit outages", lambda r: r["section"] == "new"),
                      ("Public footbridges", lambda r: r["mode"] == "bridge"),
                      ("Facilities", lambda r: r["mode"] == "facility"),
                      ("Work specification", lambda r: r["mode"] == "specification"),
                      ("Related directions", lambda r: r["mode"] == "associated")):
        selected, data = select(rows, result, fn)
        if not selected:
            print(label, "no eligible sources")
        elif label in ("Norwegian", "Surface"):
            print(label, json.dumps(measure(selected, data)))
        elif label == "Related directions":
            alternating(selected, data["scores"])
        else:
            evaluate(selected, data["scores"], label)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true")
    cli.add_argument("--development", action="store_true")
    args = cli.parse_args()
    if (args.record or args.development) and not args.captures:
        cli.error("--record and --development require --captures")
    if args.development:
        development(args.captures)
    else:
        run(args.captures, args.record)
