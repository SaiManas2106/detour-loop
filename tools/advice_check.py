"""Hold passenger-specific advice for a second read, and count the reviews it adds."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from advice_context import AUDIENCE
from tools import actions_check as prior
from tools.actions_check import audit, reader, check, evaluate, template, unseen


NEW = "advice-field-20261229.json"
VERSIONS = (("before", reader.predict_actions), ("current", reader.predict))


def previous(folder):
    count, samples = prior.previous(folder)
    recent = check.captured(folder, prior.prior.NEW, check.fresh(linked=True))
    return count + 1, set(samples).union(t for _, t in recent)


def screen(folder, rows):
    prior.screen(folder, rows, filename=NEW, history=previous, pending=check.fresh(assistance=True))


def observations(rows, folder, fresh):
    if fresh:
        screen(folder, rows)
    captures = dict(check.captured(folder, NEW if fresh else prior.NEW, rows))
    scores = check.evaluate(rows, captures, VERSIONS)
    # A cheap comparison uses exactly the same audience vocabulary without
    # looking for an associated action. Never inspect a label to flag a case.
    keywords = {key: bool(AUDIENCE.search(t)) for key, t in captures.items()}
    return dict(scores=scores, keywords=keywords)


def workload(rows, report):
    scores, keywords = report["scores"], report["keywords"]
    if list(scores) != ["before", "current"] or set(keywords) != {r["id"] for r in rows}:
        raise ValueError("Check order and keyword coverage")
    counts = {name: Counter(seen=0, referred=0, caught=0, missed=0, extra=0)
              for name in ("before", "current", "keywords", "all")}
    gains = []
    for row, a, b in zip(rows, scores["before"], scores["current"], strict=True):
        if (row["id"] != a["id"] or type(row["condition"]) is not bool
                or type(keywords[row["id"]]) is not bool):
            raise ValueError("Invalid reference")
        if any(a[k] != b[k] for k in a if k not in ("conditions", "held")):
            raise ValueError("Equipment predictions changed")
        need = row["condition"]
        flags = {name: bool(p["conditions"]) and p["held"] for name, p in (("before", a), ("current", b))}
        flags.update(keywords=keywords[row["id"]], all=True)
        for key, flag in flags.items():
            c = counts[key]
            c["seen"] += 1
            c["referred"] += int(flag)
            c["caught"] += int(flag and need)
            c["missed"] += int(not flag and need)
            c["extra"] += int(flag and not need)
        gains.append(int(need) * (int(flags["current"]) - int(flags["before"])))
    if len(gains) < 2:
        raise ValueError("At least two independent publishers required")
    total = sum(gains)
    return dict(methods={method: dict(c) for method, c in counts.items()},
                gains=gains.count(1), losses=gains.count(-1),
                leave_one=[total-max(gains), total-min(gains)])


def run(fresh=False, folder=None, history=None, record=False):
    rows = check.fresh(assistance=not fresh, advice=fresh)
    title = "assistance-advice-" + ("results" if fresh else "retest")
    if folder:
        result = observations(rows, folder, fresh)
        if record:
            with (ROOT / "data" / (title + ".json")).open("x", encoding="utf-8", newline="\n") as out:
                json.dump(result, out, ensure_ascii=False, indent=2)
                out.write("\n")
        if result != audit.read(title):
            raise ValueError("Original observations changed")
    result = audit.read(title)
    scores = result["scores"]
    if not fresh and scores["before"] != audit.read("assistance-actions-results")["current"]:
        raise ValueError("Prior reader drift")
    if not all(unseen(r) and r["src"] == "direct" for r in rows):
        raise ValueError("Only newly registered direct publishers in each first test")
    for field in ("agency", "pattern", "sha256", "id"):
        if len({r[field] for r in rows}) != len(rows):
            raise ValueError("Repeated source or template")
    evaluate(rows, scores, "Confirmation" if fresh else "Development")
    print(json.dumps(workload(rows, result)))
    if history:
        prior.archive(history, history=previous, versions=VERSIONS)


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
