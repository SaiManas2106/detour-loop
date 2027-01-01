"""Audit the prospectively frozen comparison. Originals are optional for a full replay."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import complete_eval as trial
from tools.replacement_audit import summarize
from tools.wording_panel import require

PINS = {
    "tools/complete_eval.py": "01ceea753360409446e270a13fd6aa44dd16df160c55e7718cb35eacd21b3f52",
    "data/complete-scores.json": "57bdeab441499ad7ee6e498edd33984e078fe373092fd0b8220eace066a986fd"
}


def audit(folder=None):
    trial.main.pinned(PINS)
    pages, key = trial.locked()
    data = json.loads(trial.RECORD.read_bytes())
    totals = trial.grade(data, pages, key)
    expected = {
        "three": [(45, 52, 68, 0, 0, 2, 2, 6, 3, 19, 0), (51, 58, 68, 0, 0, 2, 2, 6, 3, 19, 0)],
        "pair": [(51, 56, 68, 0, 0, 2, 2, 6, 5, 17, 0), (55, 60, 68, 0, 0, 2, 2, 6, 5, 17, 0)],
        "rivals": [(6, 24, 12, 0, 13, 59, 27, 29, 4, 10, 0), (6, 24, 12, 0, 13, 59, 33, 35, 4, 10, 0)],
        "stress": [(57, 80, 80, 0, 13, 61, 29, 35, 9, 27, 0), (61, 84, 80, 0, 13, 61, 35, 41, 9, 27, 0)],
    }
    for c, values in expected.items():
        require([summarize(totals[c][k]) for k in ("prior", "single")] == values, "Changed results in "+c)
    require(trial.base.last.decision(totals) == {"all successes kept": True, "fewer unsupported": False,
            "suggestion precision": False, "request precision": False}, "Unexpected release conditions")
    for site in data:
        reduced = trial.grade(data, pages, key, omit=site)["stress"]["single"]
        require(reduced["gained"] >= 3 and reduced["gained_requests"] >= 4
                and not (reduced["lost"] or reduced["lost_requests"]), "Site omission changed the conclusion")
    diff = list(trial.changes(data, key))
    require(len(diff) == 16, "Unexpected changes")
    for site, i, c, labels, old, new, indirect in diff:
        require(not indirect and old[1] == "abstain" and (
            (new[0] is not None and labels[new[0]] == "D")
            or (c == "rivals" and new[1] == "ask" and labels[1:] == "II")), "Unexpected loss")
    votes, implied = Counter(), Counter()
    for site, rows in data.items():
        for i, row in enumerate(rows, 1):
            for j, verdict in enumerate(row["proof"]):
                labels = key["triples"][site][i-1]
                votes[labels[j], verdict] += 1
                if [i, j+1] in key["indirect"][site]:
                    implied[verdict] += 1
    require(votes.total() == 219 and votes["D", "answer"] == 26 and
            sum(n for (_, label), n in votes.items() if label in ("answer", "indirect")) == 29 and
            implied == {"partial": 12, "unrelated": 6, "answer": 1}, "Standalone results changed")
    if folder is not None:
        groups = trial.select(pages, folder)
        require(trial.calculate(groups, saved=data) == data, "Source or decision drift")
        # A separate, retrospective check of the previous release on the same passages.
        previous = trial.last.calculate(groups, saved=data)
        earlier = trial.last.grade(previous, pages, key)["stress"]["single"]
        require(summarize(earlier) == (55, 73, 80, 2, 8, 61, 34, 42, 7, 27, 0)
                and earlier["lost_indirect"] == 2, "Withdrawal comparison changed")
        print("Previous withdrawal safeguard", trial.metrics(earlier))
    for k, row in totals["stress"].items():
        print(k, trial.metrics(row))
    print("19 sufficient indirect passages, standalone votes", dict(implied))
    print("Advisory only. Neither precision target was met.")
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path)
    audit(parser.parse_args().local)
