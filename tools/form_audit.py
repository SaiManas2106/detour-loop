"""Audit the untouched FAQs separately from fictional wording substitutions."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import form_eval as trial, form_practice as practice
from tools.wording_panel import require

PINS = {
    "tools/form_eval.py": "55ef4e0a035c3b9dd24542505c03cdc8d876ada2e08cd0006387467d9075edc6",
    "tools/form_practice.py": "72c142071ad17c03116999d63129997496e8ae2a06d2f2e4594bb3e674bcfbf8",
    "data/form-scores.json": "96685b2fde8ed3c19d873e06dab75896a1e9506ee4fb85cbfa0cf0ed825fde3d",
    "data/form-practice.json": "116e8d3ef5267e00ca3a698b453b190e2c5f8d140f164a939980c4498e0bd868"
}


def audit(folder=None):
    trial.main.pinned(PINS)
    pages, key = trial.locked()
    data = json.loads(trial.RECORD.read_bytes())
    totals = trial.grade(data, pages, key)
    eq = trial.grade(data, pages, dict(key, indirect=key["equivalent"]))
    changed, errors = [], Counter()
    for site, batch in data.items():
        for i, row in enumerate(batch):
            for context in trial.CONTEXTS:
                old, _, new = row[context][:3]
                if old != new:
                    changed.append((site, i+1, context))
                    require(old[0] is not None and key["triples"][site][i][old[0]] == "I"
                            and new == [None, "abstain", "different_subject"], "Unexpected change")
                if context != "three" and new[0] is not None and key["triples"][site][i][new[0]] != "D":
                    errors[new[2]] += 1
    require(sorted(changed) == [("starr", 1, "rivals"), ("vt", 1, "rivals")], "Changes differ")
    for method, expected in (("prior", (25, 21)), ("single", (23, 19))):
        s = totals["stress"][method]
        require(tuple(s[k] for k in ("n", "D", "answerable", "U", "ask", "correct", "empty",
                                      "found", "indirect", "lost", "lost_requests"))
                == (164, 66, 82, 2, 43, 36, 79, 10, 14, 0, 0), "Check primary counts")
        require((s["I"], s["unsupported"]) == expected, "Check insufficient suggestions")
        group = eq["stress"][method]
        require((group["found"], group["indirect"]) == (13, 24), "Check equivalent descriptions")
        print(method, trial.metrics(s), "equivalent", group["found"], "/", group["indirect"])
    passed = trial.base.last.decision(totals)
    require(passed == {"fewer unsupported": True, "all successes kept": True,
                       "suggestion precision": False, "request precision": False}, "Release decision changed")
    print("Release conditions", passed)
    print("Insufficient or uncertain suggestions by decision rule", dict(errors))
    rows = json.loads(practice.RECORD.read_bytes())
    require(practice.score(saved=rows) == rows, "Practice decisions differ")
    practice.tally(rows)
    if folder:
        groups = trial.select(pages, folder)
        require(data == trial.calculate(groups, saved=data), "Primary replay differs")
        print("Rechecked the source selection, both ID orders and model decisions")
    print("82 original questions and 10 separate practice pairs verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path)
    audit(parser.parse_args().local)
