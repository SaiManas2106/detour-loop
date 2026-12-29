"""Replay complete questions at different review depths, without a network or model call."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import followup, wide_eval

METHODS = ("hybrid", "local", "third", "combined", "matched", "all")
DATA = ROOT / "data"


def choices(hybrid, local):
    """Select without an answer key. Neither ranking supplies an approval."""
    if len(hybrid) != 12 or len(local) != 12 or len(set(hybrid)) != 12 or set(hybrid) != set(local):
        raise ValueError("Both orders must contain the same twelve unique IDs")
    combined = list(dict.fromkeys(hybrid[:2] + local[:2]))
    return dict(hybrid=hybrid[:2], local=local[:2], third=hybrid[:3],
                combined=combined, matched=hybrid[:len(combined)], all=hybrid[:])


def assess(opened, key):
    required = set(key)
    shown = set(opened)
    if len(required) != len(key) or len(opened) != len(shown):
        raise ValueError("Duplicate reference or proposed line")
    missing = required - shown
    if not required:
        status = "absent"
    elif not missing:
        status = "complete"
    elif required == missing:
        status = "miss"
    else:
        status = "partial"
    return dict(status=status, lines=len(shown), useful=len(required & shown),
                extra=len(shown - required), missing=sorted(missing))


def summarize(rows, method):
    cases = [assess(r["choices"][method], r["expected"]) for r in rows]
    return dict(**{k: sum(c[k] for c in cases) for k in ("lines", "useful", "extra")},
                **{k: sum(c["status"] == k for c in cases)
                   for k in ("complete", "partial", "miss", "absent")},
                unsupported_lines=sum(c["lines"] for c in cases if c["status"] == "absent"))


def replay(split):
    if split not in ("test", "follow"):
        raise ValueError("Unknown group")
    prefix = "wide-test" if split == "test" else "hold9"
    original = wide_eval.evaluate("test") if split == "test" else followup.evaluate()
    if original != json.loads((DATA / (prefix + "-scores.json")).read_bytes()):
        raise ValueError("Original search replay changed")
    queries = wide_eval.load("test")[1] if split == "test" else followup.prompts()[0]
    pools, _ = followup.groups()
    ranks = json.loads((DATA / (prefix + "-hits.json")).read_bytes())["hits"]
    rows = []
    for q, score in zip(queries, original["results"], strict=True):
        pool, _ = pools[q["station"]]
        hybrid = [h["id"] for h in ranks[q["id"]]]
        local = [h["id"] for h in wide_eval.bm25(q["query"], pool)]
        options = choices(hybrid, local)
        if (set(hybrid) != set(pool) or set(q["expected"]) - set(pool)
                or q["id"] != score["id"] or options["hybrid"] != score["raw"]
                or options["local"] != score["bm25"]):
            raise ValueError("Mismatched recording " + q["id"])
        rows.append(dict(id=q["id"], station=q["station"], expected=q["expected"], choices=options))
    return dict(summary={method: summarize(rows, method) for method in METHODS}, cases=rows)


def run():
    report = {name: replay(name) for name in ("test", "follow")}
    for name, result in report.items():
        for key, row in result["summary"].items():
            print(name, key, *(row[f] for f in ("lines", "useful", "extra", "complete", "partial",
                                               "miss", "absent", "unsupported_lines")))
    filename = DATA / "review-depth.json"
    if sys.argv[1:] == ["--record"]:
        with filename.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(report, out, ensure_ascii=False, indent=2)
            out.write("\n")
    if json.loads(filename.read_bytes()) != report:
        raise ValueError("Review totals or choices changed")


if __name__ == "__main__":
    run()
