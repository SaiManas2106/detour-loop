"""Audit two prospective tests and the separate local citation recovery exercise."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import context_guard_eval as first, selected_eval as second
from tools.complete_eval import require
from tools.fare_eval import pinned
from tools.handoff_drill import run as drill

PINS = {
    "data/context-decisions.json": "fd5add7166bb82ee14f9ef1227aa65f820f0d6efdd5f7a5e164ba3851b4b7b05",
    "data/context-scores.json": "59ab58f4bfd899ccd9a763fc87bad92491d5e04824e1fdcb4e054558c88a8721",
    "data/selected-context-decisions.json": "afb2564b756fc341c74a1319d60ecc5e086962c8e18eb150bb25d7e67fda881f",
    "data/selected-context-scores.json": "19dee9ae6ca4c3e618c569671402a551d7a480f73d9303963536bc1e4ce6fe0a",
    "tools/context_guard_eval.py": "d6b9e7d645b100f3ad7598113ea961710a9df6f187b1dbba38cfb37c07356248",
    "tools/selected_eval.py": "e13622a63255109a8bfdacea80014463295592ceb4752952929347a35a493613",
    "tools/selected_panel.py": "3f43fec006d35dc56e9ac85103b9e0449fcc32d241f74c50a89e069c30a13070",
    "tools/handoff_drill.py": "323de1b79186de674cade6b4ec93f1ed2f72832039d0df22cdacd0b8450cd637",
    "tools/review_replacement.py": "a6d9eefafcf914dbfbd5729bef96818c423706805c45761a6d2f48ff0c2060ed",
    "review_handoff.py": "8219a5decebd0414c150a22c47788c7fb5de114db84491edea6b6234017153c1"
}


def shape(rows):
    return [[x[k] for k in ("n", "valid", "suggestions", "answerable", "found", "asked", "gaps",
                            "unsupported", "recognized", "implied", "deferred", "lost_valid",
                            "lost_recognized", "lost_found")] for x in rows]


def failure_origins(data, key):
    """Where can a selected-source guard even intervene on the primary comparison?"""
    counts = Counter()
    for item, decisions in data.items():
        site, index = item.split(".")
        labels = key["triples"][site][int(index)-1]
        previous = decisions["original"][0]
        for test in ("pair", "rivals"):
            removed = first.SETTINGS[test]
            now = decisions[test]["actions"][1][0]
            if now is None or any(x != "I" for i, x in enumerate(labels) if i != removed):
                continue
            counts["same" if now == previous else "replaced" if previous == removed
                   else "no_selection" if previous is None else "changed"] += 1
    return counts


def audit():
    pinned(PINS)
    for study, expected, origins in (
        (first, {
            "paired": [[112,39,59,57,27,33,48,12,7,13,20,0,0,0], [112,38,54,57,28,35,48,9,7,13,23,1,0,0]],
            "all": [[168,76,99,109,28,40,49,12,11,19,29,0,0,0], [168,74,93,109,29,42,49,9,11,19,33,2,0,0]],
            "selected": [[37,0,7,3,20,21,33,6,0,0,9,0,0,0], [37,0,4,3,21,23,33,4,0,0,10,0,0,0]],
        }, dict(same=3, replaced=4, no_selection=2)),
        (second, {
            "paired": [[66,22,28,38,18,25,27,6,5,18,13,0,0,0], [66,21,27,38,18,25,27,6,4,18,14,1,1,0]],
            "all": [[99,42,50,68,18,30,29,8,8,26,19,0,0,0], [99,41,49,68,18,30,29,8,7,26,20,1,1,0]],
            "selected": [[18,3,6,4,10,11,14,3,2,3,1,0,0,0], [18,2,5,4,10,11,14,3,1,3,2,1,1,0]],
        }, dict(same=3, replaced=2, no_selection=1)),
    ):
        _, key = study.panel.locked()
        data = json.loads(study.RESULT.read_bytes())
        counts, changes = first.totals(data, key)
        for setting, rows in expected.items():
            require(shape(counts[setting]) == rows, "Changed counts for "+setting)
        require(failure_origins(data, key) == origins, "Different error sources")
        gates = first.gate(counts["paired"])
        require(not gates["preserved"] and not gates["precision"] and not gates["requests"],
                "Unexpected release decision")
        require(gates["fewer_errors"] == (study is first), "Changed direction")
        print(study.__name__, len(data), "questions", len(changes), "changes", gates, origins)
    result = drill()
    require(result == dict(withdrawals=105, rechecks=120, siblings=108, shared=15, stale_rejected=120),
            "Withdrawal rehearsal changed")
    print("Local queue", dict(result))


if __name__ == "__main__":
    audit()
