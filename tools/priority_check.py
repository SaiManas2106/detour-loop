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
from review_workload import measure, select
from tools import advice_check
from tools.nordic_check import audit, reader, check, evaluate, template, unseen

NEW = "priority-field-20261229.json"
DETOURS = "detours-field-20261229.json"
TRAVEL = "travel-field-20261229.json"
WORKS = "works-field-20261230.json"
DATED = "dated-field-20261230.json"
BANKS = "banks-field-20261230.json"
SECTIONS = "sections-field-20261230.json"
RANGES = "ranges-field-20261230.json"
ASSIGNMENTS = "assignments-field-20261230.json"
PHASES = "phases-field-20261230.json"
ROTATION = "rotation-field-20261230.json"
VERSIONS = (("before", reader.predict_nordic), ("current", reader.predict_priority))
CUES = {"before": nordic_access.cue, "current": passenger_priority.cue}
ROUTES = (("before", reader.predict_priority), ("current", reader.predict_routes))
ROUTE_CUES = dict.fromkeys(CUES, passenger_priority.cue)
EARLIER = ("multilingual", "linked", "actions", "advice", "cues", "nordic")


def screen(folder, rows, capture=NEW):
    prior = EARLIER[2:] + {
        NEW: (), DETOURS: ("priority",), TRAVEL: ("priority", "detours"),
        WORKS: ("priority", "detours", "travel"),
        DATED: ("priority", "detours", "travel", "works"),
        BANKS: ("priority", "detours", "travel", "works", "dated"),
        SECTIONS: ("priority", "detours", "travel", "works", "dated", "banks"),
        RANGES: ("priority", "detours", "travel", "works", "dated", "banks", "sections"),
        ASSIGNMENTS: ("priority", "detours", "travel", "works", "dated", "banks", "sections", "ranges"),
        PHASES: ("priority", "detours", "travel", "works", "dated", "banks", "sections", "ranges", "assignments"),
        ROTATION: ("priority", "detours", "travel", "works", "dated", "banks", "sections", "ranges",
                   "assignments", "phases"),
    }[capture]
    pending = [row for batch in prior for row in audit.read("assistance-" + batch)]
    _, older = advice_check.previous(folder)
    seen = {template(t) for t in older} | {r["pattern"] for r in pending}
    for r, (_, text) in zip(rows, check.captured(folder, capture, rows), strict=True):
        if template(text) != r["pattern"] or r["pattern"] in seen:
            raise ValueError("Check capture or template " + r["id"])
        seen.add(r["pattern"])


def observations(rows, captures, versions=VERSIONS, prompts=CUES):
    scores = check.evaluate(rows, captures, versions)
    cues = {}
    for version, values in scores.items():
        cues[version] = {}
        for result in values:
            key = result["id"]
            text = captures[key]
            cue = prompts[version](text, {"condition_spans": result["conditions"]})
            if cue and (not text[slice(*cue)] or list(nordic_access.keyword(text).span()) != cue):
                raise ValueError("Check literal evidence")
            cues[version][key] = cue
    return dict(scores=scores, prompts=cues)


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
        related = row["mode"] == "associated" and row["section"] == "related"
        reprint = row["mode"] == row.get("src") == "reprint" and row["section"] == "guidance"
        if not (related or reprint) or not target & down:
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


def preserved(rows, folder, record, capture, title, *, versions=VERSIONS, prompts=CUES, validate=guard):
    if folder:
        screen(folder, rows, capture)
        result = observations(rows, dict(check.captured(folder, capture, rows)), versions, prompts)
        if record:
            validate(rows, result)
            with (ROOT / "data" / (title + ".json")).open("x", encoding="utf-8", newline="\n") as out:
                json.dump(result, out, ensure_ascii=False, indent=2)
                out.write("\n")
        if result != audit.read(title):
            raise ValueError("Readings changed")
    result = audit.read(title)
    validate(rows, result)
    return result


def detours(folder=None, record=False):
    """Keep the one Oslo cluster, a metro closure and a board record separate."""
    rows = check.fresh(detours=True)
    groups = {"reported": ("reprint", "reprint"), "metro": ("new", "direct"),
              "airport": ("record", "direct")}
    if {r["mode"] for r in rows} != set(groups) or len({r["pattern"] for r in rows}) != len(rows):
        raise ValueError("Check supplementary groups")
    for r in rows:
        if (groups[r["mode"]] != (r["section"], r["src"]) or r["expected"] or
                not unseen(r) or bool(r["reported_substitute"]) != (r["mode"] == "airport")
                or set(r["affected"]) & set(r["reported_substitute"])):
            raise ValueError("Check supplementary control " + r["id"])
    result = preserved(rows, folder, record, DETOURS, "assistance-detours-results")
    for name in groups:
        selected, data = select(rows, result, lambda r: r["mode"] == name)
        for version, decisions in data["scores"].items():
            counts = check.measure(selected, decisions)
            print(name, version, "passages", counts["n"], "incidents or clusters",
                  len({r["family"] for r in selected}), "false recommendations", counts["extra"],
                  "warnings", counts["warnings"], "unflagged", counts["unflagged"],
                  "extra outage IDs", counts["extra_affected"], "availability labels", counts["available"][1])
        if name == "reported":
            print("Quoted Norwegian guidance", json.dumps(measure(selected, data)))


def travel(folder=None, record=False, development=False):
    """Keep Oslo development cases and different types of fresh guidance separate."""
    if development:
        for batch in (*EARLIER, "priority", "detours"):
            rows = audit.read("assistance-" + batch)
            captures = dict(check.captured(folder, batch + "-field-20261229.json", rows))
            pairs = observations(rows, captures, ROUTES, ROUTE_CUES)
            counts = guard(rows, pairs)
            if counts["lost"] or counts["current"]["extra"] > counts["before"]["extra"]:
                raise ValueError("Check route referral regression in " + batch)
            print(batch, len(rows), "development passages", counts["before"]["holds"],
                  "to", counts["current"]["holds"], "correct holds,", counts["gained"],
                  "new referrals, zero lost")
        return
    rows = check.fresh(travel=True)
    if (any(not unseen(r) or r["src"] != "direct" or r["section"] != "guidance" for r in rows)
            or any(len({r[k] for r in rows}) != len(rows) for k in ("agency", "id", "pattern"))
            or {r["mode"] for r in rows} != {"transport", "manual", "venue"}):
        raise ValueError("Check Norwegian follow-up eligibility")
    data = preserved(rows, folder, record, TRAVEL, "assistance-travel-results",
                     versions=ROUTES, prompts=ROUTE_CUES)
    for mode in ("transport", "manual", "venue"):
        group, report = select(rows, data, lambda r: r["mode"] == mode)
        print(mode, json.dumps(measure(group, report)))
        for name, results in report["scores"].items():
            counts = check.measure(group, results)
            print(name, "extra IDs", counts["extra"], "extra closures", counts["extra_affected"])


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
    result = preserved(rows, folder, record, NEW, "assistance-priority-results")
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
    group = cli.add_mutually_exclusive_group()
    cli.add_argument("--development", action="store_true")
    group.add_argument("--detours", action="store_true")
    group.add_argument("--travel", action="store_true")
    args = cli.parse_args()
    if (args.record or args.development) and not args.captures:
        cli.error("--record and --development require --captures")
    if args.development and (args.record or args.detours):
        cli.error("--development conflicts with --record and --detours")
    if args.travel:
        travel(args.captures, args.record, args.development)
    elif args.development:
        development(args.captures)
    elif args.detours:
        detours(args.captures, args.record)
    else:
        run(args.captures, args.record)
