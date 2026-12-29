"""Compare approach-aware reading against the frozen section reader."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import handoff_check as prior, handoff_cases
from tools.clause_check import column_cases, notice_layout_cases, role_cases
from tools.clause_check import audit, check, evaluate, reader, subset, template, unseen

VERSIONS = (("before", reader.predict_handoff), ("current", reader.predict_arrival))
NEW = "arrival-field-20261229.json"


def previous(folder):
    count, samples = prior.previous(folder)
    recent = dict(check.captured(folder, prior.NEW, check.fresh(handoff=True)))
    return count + 1, set(samples).union(recent.values())


def screen(folder, rows):
    _, earlier = previous(folder)
    seen = {template(t) for t in earlier}
    for r, (_, text) in zip(rows, check.captured(folder, NEW, rows), strict=True):
        if template(text) != r["pattern"]:
            raise ValueError("Check capture for " + r["id"])
        if r["pattern"] in seen and r["section"] not in ("prior", "related"):
            raise ValueError("Duplicate template " + r["id"])
        seen.add(r["pattern"])


def archive(folder):
    count, texts = prior.previous(folder)
    weights = reader.load()
    changes = {}
    for text in sorted(texts):
        old = reader.predict_handoff(text, weights)
        new = reader.predict_arrival(text, weights)
        if old != new:
            keys = sorted(k for k in set(old) | set(new) if old.get(k) != new.get(k))
            for key in keys:
                if key == "ambiguous_approach" and new.get(key) is True:
                    continue
                if key not in ("qualified", "condition_spans", "access_points") or any(
                        item not in new[key] for item in old.get(key, [])):
                    raise ValueError("Review change", audit.digest(text), keys)
            changes[audit.digest(text)] = keys
    print(count, "files", len(texts), "distinct earlier texts", len(changes), "with additional context")
    return changes


def field_limits(rows, scores):
    """Expose the dependence on one interpretation without changing the registered labels."""
    observed = scores["current"]
    selected = [(r, o) for r, o in zip(rows, observed, strict=True) if unseen(r)]
    positives = [(r, o) for r, o in selected if r["expected"]]
    complete = []
    for row, output in positives:
        m = check.measure([row], [output])
        if (not any(m[k] for k in ("extra", "missed", "unflagged", "extra_affected", "control_warnings"))
                and not any(sum(m[k][1:]) for k in ("conditional", "available", "locations", "goods", "staff"))):
            complete.append(row["id"])
    print("New positive passages matching all scored fields", len(complete), "of", len(positives), complete)
    for title, alternate in (
        ("Omit the disputed hospital paragraph", [(r, o) for r, o in selected if r["id"] != "outreach"]),
        ("Treat directions to lift 1 as a landmark",
         [(dict(r, expected=["2"]) if r["id"] == "outreach" else r, o) for r, o in selected]),
    ):
        pairs = [(set(r["expected"]), set(o["recommendations"])) for r, o in alternate]
        print(title, "correct / extra / missed", sum(len(a & b) for a, b in pairs),
              sum(len(b - a) for a, b in pairs), sum(len(a - b) for a, b in pairs))


def run(fresh=False, folder=None, history=None, record=False):
    rows = check.fresh(arrival=fresh, handoff=True)
    name = "assistance-arrival-" + ("results" if fresh else "retest")
    if folder:
        if fresh:
            screen(folder, rows)
        observed = check.replay(rows, folder, NEW if fresh else prior.NEW, VERSIONS)
        if record:
            with (ROOT / "data" / (name + ".json")).open("x", encoding="utf-8", newline="\n") as out:
                json.dump(observed, out, ensure_ascii=False, indent=2)
                out.write("\n")
        if observed != audit.read(name):
            raise ValueError("Replayed readings changed")
    scores = audit.read(name)
    evaluate(rows, scores, "All sources" if fresh else "Development")
    if fresh:
        for label, fn in (
            ("New publishers", unseen),
            ("New originals", lambda r: unseen(r) and r["src"] != "indexed"),
            ("New indexed", lambda r: unseen(r) and r["src"] == "indexed"),
            ("New numbered transit", lambda r: unseen(r) and r["section"] == "new" and bool(r["expected"])),
        ):
            subset(rows, scores, label, fn)
        field_limits(rows, scores)
        for group in sorted({r["section"] for r in rows}):
            subset(rows, scores, group, lambda r: r["section"] == group)
        return
    if scores["before"] != audit.read("assistance-handoff-results")["current"]:
        raise ValueError("Earlier results changed")
    for make in (check.bench.access_cases.cases, check.passenger_cases.cases,
                 notice_layout_cases.cases, role_cases.cases, column_cases.cases, handoff_cases.cases):
        sample, results = check.synthetic(make, (VERSIONS[0], VERSIONS[-1]))
        check.compare(sample, results)
        if results["before"] != results["current"]:
            raise ValueError("Prior control changed " + make.__module__)
    if history:
        archive(history)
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
