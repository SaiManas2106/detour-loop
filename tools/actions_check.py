"""Measure access referrals without changing passenger IDs or outage warnings."""
from pathlib import Path
import argparse
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import linked_check as prior
from tools.linked_check import audit, reader, check, evaluate, subset, template, unseen


NEW = "actions-field-20261229.json"
VERSIONS = (("before", reader.predict_linked), ("current", reader.predict_actions))


def previous(folder):
    count, samples = prior.previous(folder)
    recent = dict(check.captured(folder, prior.prior.NEW, check.fresh(multilingual=True)))
    return count + 1, set(samples).union(recent.values())


def screen(folder, rows, *, filename=NEW, history=previous, pending=None):
    _, earlier = history(folder)
    if pending is None:
        pending = check.fresh(linked=True)
    seen = {template(t) for t in earlier} | {r["pattern"] for r in pending}
    owners = set()
    for r, (_, text) in zip(rows, check.captured(folder, filename, rows), strict=True):
        owner = check.operator_gate.key(r["agency"])
        if (not unseen(r) or r["src"] != "direct" or r["pattern"] != template(text)
                or owner in owners or r["pattern"] in seen):
            raise ValueError("Check new direct source " + r["id"])
        owners.add(owner)
        seen.add(r["pattern"])


def archive(folder, *, history=previous, versions=VERSIONS):
    count, texts = history(folder)
    weights = reader.load()
    changes = 0
    for t in texts:
        a, b = [fn(t, weights) for _, fn in versions]
        if a == b:
            continue
        changes += 1
        if (any(a.get(k) != b.get(k) for k in ("model", "affected", "staff", "goods", "warnings", "evidence"))
                or any(s not in b["condition_spans"] for s in a["condition_spans"])):
            raise ValueError("Check prior evidence " + audit.digest(t))
    print(count, "files", len(texts), "earlier texts,", changes, "changed readings")


def run(fresh=False, folder=None, history=None, record=False):
    rows = check.fresh(linked=not fresh, assistance=fresh)
    title = "assistance-actions-" + ("results" if fresh else "retest")
    if folder:
        if fresh:
            screen(folder, rows)
        scores = check.replay(rows, folder, NEW if fresh else prior.NEW, VERSIONS)
        if record:
            with (ROOT / "data" / (title + ".json")).open("x", encoding="utf-8", newline="\n") as out:
                json.dump(scores, out, ensure_ascii=False, indent=2)
                out.write("\n")
        if scores != audit.read(title):
            raise ValueError("First observations changed")
    scores = audit.read(title)
    if not fresh and scores["before"] != audit.read("assistance-linked-results")["current"]:
        raise ValueError("Previous reference changed")
    for a, b in zip(scores["before"], scores["current"], strict=True):
        if any(a[k] != b[k] for k in ("id", "recommendations", "affected", "goods", "staff", "warned")):
            raise ValueError("Equipment predictions changed")
    evaluate(rows, scores, "Confirmation" if fresh else "Development")
    if history:
        archive(history)
    if not fresh:
        subset(rows, scores, "Previously new publishers", unseen)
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
