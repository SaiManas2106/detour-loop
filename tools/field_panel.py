"""Build a blank offline review form and compare two independently collected votes."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import multilingual_check, linked_check, actions_check, advice_check, cues_check, nordic_check, priority_check
from review_workload import measure, select
from tools.actions_check import audit, unseen

ROUNDS = {"multilingual": multilingual_check.NEW, "linked": linked_check.NEW, "actions": actions_check.NEW,
          "advice": advice_check.NEW, "cues": cues_check.NEW, "nordic": nordic_check.NEW,
          "priority": priority_check.NEW, "travel": priority_check.TRAVEL,
          "works": priority_check.WORKS, "dated": priority_check.DATED,
          "banks": priority_check.BANKS, "sections": priority_check.SECTIONS,
          "ranges": priority_check.RANGES, "assignments": priority_check.ASSIGNMENTS,
          "phases": priority_check.PHASES, "staggered": priority_check.ROTATION}
FIELDS = ("passenger", "closed", "condition", "decision")
OPTIONS = {"condition": ("yes", "no", "?"), "decision": ("keep", "clarify", "hold", "?")}
SIDES = ("none", "north", "east", "south", "west", "other", "?")
VERSION = "field-1"


def catalog(*, norwegian=False):
    """Never include the project's labels, publisher notes or model outputs in the form."""
    items = {}
    for batch, filename in ROUNDS.items():
        if norwegian and batch != "priority":
            continue
        doc = (ROOT / "docs" / (batch + "-sources.md")).read_text(encoding="utf-8")
        langs = dict(re.findall(r"^\| ([a-z0-9-]+) \| .+? \| ([a-z]{2}) \|", doc, re.M))
        for row in audit.read("assistance-" + batch):
            if not unseen(row):
                continue
            if norwegian and langs[row["id"]] != "no":
                continue
            digest = row["sha256"]
            if digest in items:
                raise ValueError("Repeated source")
            items[digest] = dict(batch=batch, lang=langs[row["id"]], file=filename, key=row["id"])
    return items


def form(*, norwegian=False):
    template = (ROOT / "web" / "field-review.html").read_text(encoding="utf-8")
    safe = json.dumps(catalog(norwegian=norwegian), sort_keys=True).replace("<", r"\u003c")
    return template.replace("/*CATALOG*/{}", safe).replace("/*VERSION*/''", json.dumps(VERSION))


def ids(raw):
    if raw == "?":
        return None
    if raw == "none":
        return ()
    if not isinstance(raw, str) or not re.fullmatch(r"[A-Z0-9-]{1,10}(,[A-Z0-9-]{1,10}){0,31}", raw):
        raise ValueError("Expected printed IDs, none or ?")
    parts = raw.split(",")
    if len(set(parts)) != len(parts) or not all(
            re.fullmatch(r"(?:[A-Z]{1,4}-?)?\d{1,5}[A-Z]?|[A-Z]", p) for p in parts):
        raise ValueError("Check ID format")
    return tuple(sorted(parts))


def validate(sheet, items):
    if (not isinstance(sheet, dict) or set(sheet) != {"version", "slot", "session", "answers"}
            or sheet["version"] != VERSION or sheet["slot"] not in ("A", "B")
            or not isinstance(sheet["session"], str) or not re.fullmatch("[0-9a-f]{32}", sheet["session"])):
        raise ValueError("Invalid form or review session")
    answers = sheet["answers"]
    if not isinstance(answers, dict) or not answers or not answers.keys() <= items.keys():
        raise ValueError("No matching source versions")
    for key, vote in answers.items():
        street = items[key]["batch"] == "street"
        required = set(FIELDS) | ({"side"} if street else set())
        if not isinstance(vote, dict) or set(vote) != required:
            raise ValueError("Invalid vote")
        if street and vote["side"] not in SIDES:
            raise ValueError("Invalid alternative location")
        for field in ("passenger", "closed"):
            ids(vote[field])
        if any(vote[field] not in choices for field, choices in OPTIONS.items()):
            raise ValueError("Invalid choice")


def prediction(p, field):
    if field == "condition":
        return "yes" if p["conditions"] and p["held"] else "no"
    if field == "passenger":
        return tuple(sorted(p["recommendations"]))
    return tuple(sorted({r["id"] for r in p["affected"]}))


def coverage(*sheets, norwegian=False):
    """Report the need for another reader without exposing votes or running the scoring step."""
    items = catalog(norwegian=norwegian)
    if not 1 <= len(sheets) <= 2:
        raise ValueError("Supply one or two sessions")
    for sheet in sheets:
        validate(sheet, items)
    if len(sheets) == 2 and (sheets[0]["slot"] == sheets[1]["slot"] or
                             sheets[0]["session"] == sheets[1]["session"]):
        raise ValueError("Two separate review sessions required")
    result = {}
    for h, row in items.items():
        counts = result.setdefault(row["lang"], dict(absent=0, one_only=0, paired=0))
        n = sum(h in s["answers"] for s in sheets)
        counts[("absent", "one_only", "paired")[n]] += 1
    return dict(sorted(result.items()))


def compare(a, b, *, independent=False, norwegian=False):
    items = catalog(norwegian=norwegian)
    for sheet in (a, b):
        validate(sheet, items)
    if a["slot"] == b["slot"] or a["session"] == b["session"]:
        raise ValueError("Two separate review sessions required")
    if not independent:
        raise ValueError("Facilitator must confirm independent reviews before scoring")
    stats = {}
    for group in ROUNDS:
        targets = {h for h, row in items.items() if row["batch"] == group}
        submitted = targets.intersection(a["answers"].keys() | b["answers"].keys())
        if not submitted:
            continue
        overlap = submitted.intersection(a["answers"], b["answers"])
        saved = audit.read("assistance-" + group + "-results")
        packet = saved
        saved = packet.get("scores", packet)
        judgments = {}
        outputs = {k: {r["id"]: r for r in scores} for k, scores in saved.items()}
        summary = dict(eligible=len(targets), paired=len(overlap), one_only=len(submitted-overlap),
                       absent=len(targets-submitted))
        for field in FIELDS:
            counts = Counter(agree=0, conflict=0, unsure=0)
            for h in overlap:
                x, y = [sheet["answers"][h][field] for sheet in (a, b)]
                if "?" in (x, y):
                    counts["unsure"] += 1
                    continue
                if field in ("passenger", "closed"):
                    x, y = ids(x), ids(y)
                if x != y:
                    counts["conflict"] += 1
                    continue
                counts["agree"] += 1
                if field == "decision":
                    counts[x] += 1
                    continue
                if field == "condition":
                    judgments[items[h]["key"]] = x == "yes"
                exact = set()
                for name, results in outputs.items():
                    value = prediction(results[items[h]["key"]], field)
                    if x == value:
                        exact.add(name)
                    counts[name + "_exact"] += int(x == value)
                    if field == "condition":
                        counts[name + "_miss"] += int(x == "yes" and value == "no")
                        counts[name + "_extra"] += int(x == "no" and value == "yes")
                    else:
                        counts[name + "_miss"] += len(set(x) - set(value))
                        counts[name + "_extra"] += len(set(value) - set(x))
                if exact == {"before", "current"}:
                    counts["both_exact"] += 1
                elif not exact:
                    counts["neither_exact"] += 1
                else:
                    counts["only_" + next(iter(exact))] += 1
            summary[field] = dict(counts)
        if "prompts" in packet and judgments:
            # Only paired, definite judgments may decide whether a prompt was helpful.
            # Construct the reference from the votes. Do not copy any project labels.
            rows = [{"id": item["id"], "condition": judgments.get(item["id"])}
                    for item in saved["before"]]
            subset, readings = select(rows, packet, lambda row: row["id"] in judgments)
            if len(subset) != len(judgments):
                raise ValueError("Missing paired output")
            queue = measure(subset, readings)
            queue.pop("leave_one")
            summary["referrals"] = dict(agreed=len(subset), **queue)
        stats[group] = summary
    return stats


def unique(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("Repeated response key")
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--score", type=Path, nargs=2)
    mode.add_argument("--coverage", type=Path, nargs="+")
    cli.add_argument("--independent", action="store_true")
    cli.add_argument("--norwegian", action="store_true",
                     help="Restrict the form, coverage and scoring to the twelve new Norwegian passages.")
    args = cli.parse_args()
    if args.score or args.coverage:
        sheets = [json.loads(f.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
                  for f in (args.score or args.coverage)]
        result = (coverage(*sheets, norwegian=args.norwegian) if args.coverage else
                  compare(*sheets, independent=args.independent, norwegian=args.norwegian))
        print(json.dumps(result, indent=2))
    else:
        dest = ROOT / "artifacts" / ("Field-NO.html" if args.norwegian else "Field-review.html")
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(form(norwegian=args.norwegian), encoding="utf-8", newline="\n")
        print(len(catalog(norwegian=args.norwegian)), "eligible passages. Blank offline form", dest.name)
