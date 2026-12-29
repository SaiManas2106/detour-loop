"""Audit an optional second read without changing any equipment or condition decisions."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from advice_context import passenger_cue
from tools import advice_check as prior
from tools.advice_check import audit, reader, check, evaluate, template, unseen, workload

NEW = "cues-field-20261229.json"


def screen(folder, rows):
    prior.prior.screen(folder, rows, filename=NEW, history=prior.previous,
                       pending=check.fresh(assistance=True) + check.fresh(advice=True))


def observations(rows, folder, fresh):
    if fresh:
        screen(folder, rows)
    captures = dict(check.captured(folder, NEW if fresh else prior.NEW, rows))
    scores = check.evaluate(rows, captures, prior.VERSIONS)
    cues, keywords = {}, {}
    for p in scores["current"]:
        key = p["id"]
        text = captures[key]
        keywords[key] = bool(prior.AUDIENCE.search(text))
        cues[key] = passenger_cue(text, {"condition_spans": p["conditions"]})
        if cues[key] and not prior.AUDIENCE.fullmatch(text[slice(*cues[key])]):
            raise ValueError("Cue must be literal")
    return dict(scores=scores, keywords=keywords, cues=cues)


def run(fresh=False, folder=None, record=False):
    rows = check.fresh(cues=fresh, advice=not fresh)
    if not all(unseen(r) and r["src"] == "direct" for r in rows):
        raise ValueError("Expected direct sources only")
    for field in ("agency", "pattern", "sha256", "id"):
        if len({r[field] for r in rows}) != len(rows):
            raise ValueError("Repeated source or template")
    if not fresh:
        if not folder or record:
            raise ValueError("Use --captures for development, --fresh for new readings")
        result = observations(rows, folder, fresh)
        if {k: result[k] for k in ("scores", "keywords")} != audit.read("assistance-advice-results"):
            raise ValueError("Frozen reading changed")
    else:
        title = "assistance-cues-results"
        if folder:
            result = observations(rows, folder, fresh)
            if record:
                workload(rows, result)
                with (ROOT / "data" / (title + ".json")).open("x", encoding="utf-8", newline="\n") as out:
                    json.dump(result, out, ensure_ascii=False, indent=2)
                    out.write("\n")
            if result != audit.read(title):
                raise ValueError("Readings changed")
        result = audit.read(title)
    evaluate(rows, result["scores"], "New publishers" if fresh else "Development")
    print(json.dumps(workload(rows, result)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--fresh", action="store_true")
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    if args.record and not (args.captures and args.fresh):
        cli.error("--record needs --fresh and --captures")
    run(args.fresh, args.captures, args.record)
