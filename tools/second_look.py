"""Check the cost of a third line on saved search results. No answers enter selection."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import followup, review_depth, wide_eval

SPLITS = {"test": 40, "follow": 45}
METHODS = ("p2", "p3", "pCheck", "w2", "w3", "wCheck", "union", "all")


def select(first, second):
    """Only compare the membership of the two shortlists. Break ties in the original order."""
    if len(first) != 12 or len(set(first)) != 12 or len(second) != 12 or set(first) != set(second):
        raise ValueError("Check both twelve-line rankings")
    n = 2 if set(first[:2]) == set(second[:2]) else 3
    return dict(p2=first[:2], p3=first[:3], pCheck=first[:n],
                w2=second[:2], w3=second[:3], wCheck=second[:n],
                union=list(dict.fromkeys(first[:2] + second[:2])), all=first[:])


def measure(rows, method):
    """Charge each line at most once per question, including when no answer is possible."""
    report = review_depth.summarize(rows, method)
    report["after_check"] = 0
    report["lost_lines"] = []
    report["lost_answers"] = []
    for row in rows:
        wanted = set(row["expected"])
        options = row["choices"]
        if not wanted <= set(options["all"]):
            raise ValueError("Reference outside the station draft")
        found = set(options[method])
        report["after_check"] += len(found) if wanted and wanted <= found else len(options["all"])
        if method in ("pCheck", "wCheck"):
            prior = set(options[method[0] + "3"])
            report["lost_lines"] += [[row["id"], i] for i in sorted((wanted & prior) - found)]
            if wanted <= prior and not wanted <= found:
                report["lost_answers"].append(row["id"])
    return report


def compare(split, study=None):
    """Independently replay both orders and check demo text before exposing any case."""
    if split not in SPLITS:
        raise ValueError("Unexpected group")
    history = review_depth.replay(split)
    questions = wide_eval.load("test")[1] if split == "test" else followup.prompts()[0]
    pools, _ = followup.groups()
    if study is not None:
        if history != study["depth"][split]:
            raise ValueError("The original comparison changed")
        cards = [q for q in study["wide"] if q["split"] == split]
        if len(cards) != SPLITS[split] or len({q["id"] for q in cards}) != len(cards):
            raise ValueError("Check demo question coverage")
        by_id = {q["id"]: q for q in cards}
    rows, third = [], {}
    for q, old in zip(questions, history["cases"], strict=True):
        pool, _ = pools[q["station"]]
        pine = old["choices"]["all"]
        word = [item["id"] for item in wide_eval.bm25(q["query"], pool)]
        shown = select(pine, word)
        if q["id"] in third or old["id"] != q["id"] or shown["w2"] != old["choices"]["local"]:
            raise ValueError("Misaligned question or ranking")
        if study is not None:
            card = by_id.get(q["id"])
            if (not card or any(card[k] != q[k] for k in ("station", "query", "reason", "expected"))
                    or card["docs"] != [pool[i] for i in pine] or card["bm25"] != shown["w2"]):
                raise ValueError("Check demo sources, labels and ranks")
        third[q["id"]] = word[2]
        rows.append(dict(id=q["id"], choices=shown, expected=q["expected"]))
    if len(rows) != SPLITS[split]:
        raise ValueError("Incomplete question group")
    totals = {m: measure(rows, m) for m in METHODS}
    return dict(totals=totals, third=third, expanded=totals["pCheck"]["lines"] - 2*len(rows))


def build(study=None):
    return {s: compare(s, study) for s in SPLITS}


if __name__ == "__main__":
    for name, result in build().items():
        print(name, "expand", result["expanded"])
        for method, totals in result["totals"].items():
            print(method, *[totals[k] for k in ("lines", "useful", "complete", "after_check",
                                                 "lost_lines", "lost_answers")])
