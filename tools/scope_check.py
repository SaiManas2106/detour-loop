"""Score scope changes against the old raw predictions and the shipped review screen."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import entry_review
from tools import paragraph_check as prior
from tools.clause_check import audit, check, evaluate, reader, subset, template, unseen


def shipped(text, weights):
    return entry_review.editorial_screen(text, reader.predict_paragraph(text, weights))


VERSIONS = (("raw", reader.predict_paragraph), ("before", shipped), ("current", reader.predict_instructions))
NEW = "scope-field-20261229.json"


def previous(folder):
    count, samples = prior.previous(folder)
    recent = dict(check.captured(folder, prior.NEW, check.fresh(paragraphs=True)))
    return count + 1, set(samples).union(recent.values())


def screen(folder, rows):
    _, earlier = previous(folder)
    seen = {template(t) for t in earlier}
    owners = set()
    for r, (_, text) in zip(rows, check.captured(folder, NEW, rows), strict=True):
        if template(text) != r["pattern"]:
            raise ValueError("Check capture for " + r["id"])
        owner = check.operator_gate.key(r["agency"])
        if unseen(r) and (r["pattern"] in seen or owner in owners):
            raise ValueError("Repeated publisher or template " + r["id"])
        owners.add(owner)
        seen.add(r["pattern"])


def archive(folder):
    count, texts = prior.previous(folder)
    weights = reader.load()
    changes = 0
    for text in sorted(texts):
        old = shipped(text, weights)
        new = reader.predict_instructions(text, weights)
        if old != new:
            if old["model"] != new["model"] or old["affected"] != new["affected"]:
                raise ValueError("Check earlier IDs", audit.digest(text))
            if any(x not in new["condition_spans"] for x in old["condition_spans"]):
                raise ValueError("Lost condition", audit.digest(text))
            changes += 1
    print(count, "files", len(texts), "older texts,", changes, "readings changed")


def run(fresh=False, folder=None, history=None, record=False):
    rows = check.fresh(scope=fresh, paragraphs=True)
    name = "assistance-scope-" + ("results" if fresh else "retest")
    if folder:
        if fresh:
            screen(folder, rows)
        readings = check.replay(rows, folder, NEW if fresh else prior.NEW, VERSIONS)
        if record:
            with (ROOT / "data" / (name + ".json")).open("x", encoding="utf-8", newline="\n") as out:
                json.dump(readings, out, ensure_ascii=False, indent=2)
                out.write("\n")
        if readings != audit.read(name):
            raise ValueError("First readings changed")
    scores = audit.read(name)
    if list(scores) != [v for v, _ in VERSIONS] or len(rows) != len({r["id"] for r in rows}):
        raise ValueError("Unexpected methods or duplicate case")
    evaluate(rows, scores, "All sources" if fresh else "Development")
    if fresh:
        for label, fn in (
            ("New publishers", unseen),
            ("New originals", lambda r: unseen(r) and r["src"] != "indexed"),
            ("New transit", lambda r: unseen(r) and r["section"] == "new"),
            ("New numbered transit", lambda r: unseen(r) and r["section"] == "new" and
             any(any(c.isdigit() for c in code) for code in r["expected"])),
            ("New indexed", lambda r: unseen(r) and r["src"] == "indexed"),
            ("Map letters", lambda r: r["section"] == "letter-map"),
            ("New numbered directions", lambda r: unseen(r) and r["section"] in ("venue", "guide")
             and bool(r["expected"])),
            ("Comparison only", lambda r: not unseen(r)),
        ):
            subset(rows, scores, label, fn)
        return
    if scores["raw"] != audit.read("assistance-paragraphs-results")["current"]:
        raise ValueError("Original predictions changed")
    for make in (check.bench.access_cases.cases, check.passenger_cases.cases,
                 prior.notice_layout_cases.cases, prior.role_cases.cases,
                 prior.column_cases.cases, prior.handoff_cases.cases):
        sample, results = check.synthetic(make, VERSIONS[1:])
        check.compare(sample, results)
        if results["before"] != results["current"]:
            raise ValueError("Earlier controls changed " + make.__module__)
    if history:
        archive(history)
    for name, result in check.boston(VERSIONS[1:]).items():
        print("Boston", name, result["correct"], "correct", result["warnings"], "warnings")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--history", type=Path)
    cli.add_argument("--fresh", action="store_true")
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    if args.record and not args.captures:
        cli.error("--record requires --captures")
    run(args.fresh, args.captures, args.history, args.record)
