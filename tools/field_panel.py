"""Build a blank offline review form and compare two independently collected votes."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import multilingual_check, linked_check, actions_check
from tools.actions_check import audit, unseen

ROUNDS = {"multilingual": multilingual_check.NEW, "linked": linked_check.NEW, "actions": actions_check.NEW}
FIELDS = ("passenger", "closed", "condition", "decision")
OPTIONS = {"condition": ("yes", "no", "?"), "decision": ("keep", "clarify", "hold", "?")}
VERSION = "field-1"


def catalog():
    """Never include the project's labels, publisher notes or model outputs in the form."""
    items = {}
    for batch, filename in ROUNDS.items():
        doc = (ROOT / "docs" / (batch + "-sources.md")).read_text(encoding="utf-8")
        langs = dict(re.findall(r"^\| ([a-z0-9-]+) \| .+? \| ([a-z]{2}) \|", doc, re.M))
        for row in audit.read("assistance-" + batch):
            if not unseen(row):
                continue
            digest = row["sha256"]
            if digest in items:
                raise ValueError("Repeated source")
            items[digest] = dict(batch=batch, lang=langs[row["id"]], file=filename, key=row["id"])
    return items


def form():
    template = (ROOT / "web" / "field-review.html").read_text(encoding="utf-8")
    safe = json.dumps(catalog(), sort_keys=True).replace("<", r"\u003c")
    return template.replace("/*CATALOG*/{}", safe).replace("/*VERSION*/''", json.dumps(VERSION))


def ids(raw):
    if raw == "?":
        return None
    if raw == "none":
        return ()
    if not isinstance(raw, str) or not re.fullmatch(r"[A-Z0-9-]{1,10}(,[A-Z0-9-]{1,10}){0,14}", raw):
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
    for vote in answers.values():
        if not isinstance(vote, dict) or set(vote) != set(FIELDS):
            raise ValueError("Invalid vote")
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


def compare(a, b, *, independent=False):
    items = catalog()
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
                for name, results in outputs.items():
                    value = prediction(results[items[h]["key"]], field)
                    counts[name + "_exact"] += int(x == value)
                    if field == "condition":
                        counts[name + "_miss"] += int(x == "yes" and value == "no")
                        counts[name + "_extra"] += int(x == "no" and value == "yes")
                    else:
                        counts[name + "_miss"] += len(set(x) - set(value))
                        counts[name + "_extra"] += len(set(value) - set(x))
            summary[field] = dict(counts)
        stats[group] = summary
    return stats


def unique(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("Repeated response key")
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--score", type=Path, nargs=2)
    cli.add_argument("--independent", action="store_true")
    args = cli.parse_args()
    if args.score:
        sheets = [json.loads(f.read_text(encoding="utf-8-sig"), object_pairs_hook=unique) for f in args.score]
        print(json.dumps(compare(*sheets, independent=args.independent), indent=2))
    else:
        dest = ROOT / "artifacts" / "Field-review.html"
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(form(), encoding="utf-8", newline="\n")
        print(len(catalog()), "eligible passages. Blank offline form written to artifacts/Field-review.html")
