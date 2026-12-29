"""Compare free-text readers on frozen captures and pre-registered labels."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import conditions_check as prior
from tools.conditions_check import audit, reader, check, evaluate, subset, template, unseen

NEW = "multilingual-field-20261229.json"
VERSIONS = (("before", reader.predict_access_notes), ("current", reader.predict_multilingual))


def previous(folder):
    count, samples = prior.prior.previous(folder)
    recent = dict(check.captured(folder, prior.prior.NEW, check.fresh(scope=True)))
    return count + 1, set(samples).union(recent.values())


def screen(folder, rows):
    _, earlier = previous(folder)
    seen = {template(t) for t in earlier}
    seen.update(r["pattern"] for r in check.fresh(conditions=True))
    publishers = set()
    for r, (_, text) in zip(rows, check.captured(folder, NEW, rows), strict=True):
        owner = check.operator_gate.key(r["agency"])
        if r["pattern"] != template(text) or (unseen(r) and
                (r["pattern"] in seen or owner in publishers)):
            raise ValueError("Check prior exposure for " + r["id"])
        publishers.add(owner)
        seen.add(r["pattern"])


def archive(folder):
    count, samples = previous(folder)
    weights = reader.load()
    changes = []
    for text in sorted(samples):
        old, revised = (fn(text, weights) for _, fn in VERSIONS)
        if old == revised:
            continue
        if (not set(old["model"]) <= set(revised["model"]) or
                any(item not in revised.get(field, []) for field in
                    ("affected", "staff", "goods", "warnings") for item in old.get(field, []))):
            raise ValueError("Review earlier IDs " + audit.digest(text))
        if any(s not in revised["condition_spans"] for s in old["condition_spans"]):
            raise ValueError("Lost a condition " + audit.digest(text))
        changes.append(audit.digest(text))
    print(count, "files", len(samples), "earlier texts,", len(changes), "changed readings")


def run(fresh=False, folder=None, history=None, record=False):
    rows = check.fresh(conditions=not fresh, multilingual=fresh)
    title = "assistance-multilingual-" + ("results" if fresh else "retest")
    if folder:
        if fresh:
            screen(folder, rows)
        readings = check.replay(rows, folder, NEW if fresh else prior.NEW, VERSIONS)
        if record:
            with (ROOT / "data" / (title + ".json")).open("x", encoding="utf-8", newline="\n") as out:
                json.dump(readings, out, ensure_ascii=False, indent=2)
                out.write("\n")
        if readings != audit.read(title):
            raise ValueError("First observations changed")
    scores = audit.read(title)
    if list(scores) != [v for v, _ in VERSIONS] or len(rows) != len({r["id"] for r in rows}):
        raise ValueError("Check methods and unique cases")
    evaluate(rows, scores, "All sources" if fresh else "Development")
    if fresh:
        for label, fn in (
            ("New publishers", unseen),
            ("New direct", lambda r: unseen(r) and r["src"] == "direct"),
            ("New indexed", lambda r: unseen(r) and r["src"] == "indexed"),
            ("New transit", lambda r: r["section"] == "new"),
            ("New network outage", lambda r: r["id"] == "capao"),
            ("New numbered guidance", lambda r: unseen(r) and
             any(any(c.isdigit() for c in code) for code in r["expected"])),
            ("New direct numbered", lambda r: unseen(r) and r["src"] == "direct" and
             any(any(c.isdigit() for c in code) for code in r["expected"])),
            ("New numbered transit", lambda r: r["section"] == "new" and
             any(any(c.isdigit() for c in code) for code in r["expected"])),
            ("Comparison only", lambda r: not unseen(r)),
        ):
            subset(rows, scores, label, fn)
    for required in (True, False):
        subset(rows, scores, "With IDs" if required else "Without IDs",
               lambda r: (not fresh or unseen(r)) and bool(r["expected"]) == required)
    if not fresh:
        if scores["before"] != audit.read("assistance-conditions-results")["current"]:
            raise ValueError("Prior version drift")
        if history:
            archive(history)
        for name, result in check.boston(VERSIONS).items():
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
