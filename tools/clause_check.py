"""Replay before and after results and compare the learned selector to cue priority."""
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import column_cases
from tools.roles_check import HISTORY, audit, check, evaluate, notice_layout_cases, reader, role_cases, subset
from tools.train_clauses import simple

PRIOR = HISTORY + ("groups29.json", "layout29.json")
LAST = "role-followup29.json"
NEW = "clause-eval-20261229.json"


def cue_reader(text, weights):
    output = reader.predict_roles(text, weights)
    reader.clause_reader.apply(text, output, reader.base.record_affected, choose=simple)
    return output


VERSIONS = (("before", reader.predict_roles), ("cues", cue_reader), ("current", reader.predict_clauses))


def template(text):
    """For exposure screening only. No raw material goes into the registry."""
    s = unicodedata.normalize("NFKC", text).casefold()
    return audit.digest(re.sub(r"[\W_]+", "", re.sub(r"\d+", "0", s)))


def previous(folder):
    count, samples = check.archived(folder, PRIOR)
    recent = dict(check.captured(folder, LAST, check.fresh(roles=True)))
    return count + 1, set(samples).union(recent.values())


def screen(folder, rows, capture):
    _, earlier = previous(folder)
    seen = {template(t) for t in earlier}
    for r, (key, text) in zip(rows, check.captured(folder, capture, rows), strict=True):
        if r["id"] != key or template(text) != r["pattern"]:
            raise ValueError("Check capture or template for " + r["id"])
        if r["pattern"] in seen and r["section"] not in ("prior", "related"):
            raise ValueError("Repeated template in new observations")
        seen.add(r["pattern"])


def archive(folder):
    files, samples = check.archived(folder, PRIOR)
    weights = reader.load()
    changes = {}
    for text in sorted(samples):
        old = reader.predict_roles(text, weights)
        new = reader.predict_clauses(text, weights)
        if old == new:
            continue
        for key in ("model", "affected", "staff", "goods", "condition_spans", "access_points"):
            if any(item not in new.get(key, []) for item in old.get(key, [])):
                raise ValueError("Review earlier loss of " + key)
        if old["model"] != new["model"]:
            raise ValueError("Review changed passenger recommendations")
        changes[audit.digest(text)] = sorted(k for k in set(old) | set(new) if old.get(k) != new.get(k))
    print(files, "files", len(samples), "distinct earlier texts", len(changes), "changes")
    return changes


def unseen(row):
    return row["section"] not in ("prior", "related") and not (
        set(row["review"]) - {"outside direct operator outages"})


def run(fresh=False, folder=None, history=None, record=False):
    rows = check.fresh(roles=not fresh, clauses=fresh)
    title = "assistance-clauses-" + ("results" if fresh else "retest")
    if folder:
        capture = NEW if fresh else LAST
        if fresh:
            screen(folder, rows, capture)
        observed = check.replay(rows, folder, capture, VERSIONS)
        if record:
            with (ROOT / "data" / (title + ".json")).open("x", encoding="utf-8", newline="\n") as out:
                json.dump(observed, out, ensure_ascii=False, indent=2)
                out.write("\n")
        if observed != audit.read(title):
            raise ValueError("Check saved observations")
    scores = audit.read(title)
    evaluate(rows, scores, "All sources" if fresh else "Development")
    if fresh:
        for label, fn in (
            ("New publishers", unseen),
            ("New, originals checked", lambda r: unseen(r) and r["src"] != "indexed"),
            ("New, indexed", lambda r: unseen(r) and r["src"] == "indexed"),
            ("New, numbered transit replacements", lambda r: r["section"] == "new" and bool(r["expected"])),
        ):
            subset(rows, scores, label, fn)
        for group in sorted({r["section"] for r in rows}):
            subset(rows, scores, group, lambda r: r["section"] == group)
        return
    if audit.read("assistance-roles-results")["current"] != scores["before"]:
        raise ValueError("Earlier results changed")
    evaluate(*check.synthetic(column_cases.cases, VERSIONS), "Column permutations")
    for make in (check.bench.access_cases.cases, check.passenger_cases.cases,
                 notice_layout_cases.cases, role_cases.cases):
        sample, results = check.synthetic(make, (VERSIONS[0], VERSIONS[-1]))
        check.compare(sample, results)
        if results["before"] != results["current"]:
            raise ValueError("Earlier authored control changed")
    if history:
        changes = archive(history)
        if changes != audit.read("clause-archive-changes"):
            raise ValueError("Review new changes in previous archive")
    for name, result in check.boston((VERSIONS[0], VERSIONS[-1])).items():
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
