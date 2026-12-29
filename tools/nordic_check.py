"""Preserve an independent first reading of Scandinavian assistance instructions."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import nordic_access
from tools import actions_check, advice_check
from tools.cues_check import audit, reader, check, evaluate, template, unseen, workload

NEW = "nordic-field-20261229.json"
VERSIONS = (("before", reader.predict_advice), ("current", reader.predict_nordic))


def screen(folder, rows):
    pending = check.fresh(assistance=True) + check.fresh(advice=True) + check.fresh(cues=True)
    actions_check.screen(folder, rows, filename=NEW, history=advice_check.previous, pending=pending)


def observations(rows, folder):
    screen(folder, rows)
    captures = dict(check.captured(folder, NEW, rows))
    scores = check.evaluate(rows, captures, VERSIONS)
    cues, keywords = {}, {}
    for p in scores["current"]:
        key = p["id"]
        text = captures[key]
        keywords[key] = bool(nordic_access.keyword(text))
        cue = nordic_access.cue(text, {"condition_spans": p["conditions"]})
        if cue and list(nordic_access.keyword(text).span()) != cue:
            raise ValueError("Check optional prompt span")
        cues[key] = cue
    return dict(scores=scores, keywords=keywords, cues=cues)


def run(folder=None, record=False):
    rows = check.fresh(nordic=True)
    if not all(unseen(r) and r["src"] == "direct" and r["lang"] in ("da", "sv", "no") for r in rows):
        raise ValueError("Expected direct Scandinavian sources")
    for field in ("agency", "pattern", "sha256", "id"):
        if len({r[field] for r in rows}) != len(rows):
            raise ValueError("Repeated source or template")
    title = "assistance-nordic-results"
    if folder:
        result = observations(rows, folder)
        if record:
            workload(rows, result)
            with (ROOT / "data" / (title + ".json")).open("x", encoding="utf-8", newline="\n") as out:
                json.dump(result, out, ensure_ascii=False, indent=2)
                out.write("\n")
        if result != audit.read(title):
            raise ValueError("Readings changed")
    result = audit.read(title)
    evaluate(rows, result["scores"], "Scandinavian publishers")
    print(json.dumps(workload(rows, result)))
    for lang in ("sv", "da", "no"):
        items = [r for r in rows if r["lang"] == lang]
        keys = {r["id"] for r in items}
        subset = dict(scores={k: [p for p in ps if p["id"] in keys] for k, ps in result["scores"].items()})
        for field in ("cues", "keywords"):
            subset[field] = {k: result[field][k] for k in keys}
        if len(items) >= 2:
            print(lang, workload(items, subset)["methods"]["current"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    if args.record and not args.captures:
        cli.error("--record needs --captures")
    run(args.captures, args.record)
