"""Cross-check locked outputs, including precision goals, gains, losses and withdrawal failure IDs."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import witness_eval as trial, witness_retrieval as search
from tools.witness_panel import main, require

PINS = {
    "tools/witness_eval.py": "8f6e28a19d8d861778e1dfafc12b6dd6b9b4706de7d179eedc91f43d78fc4250",
    "tools/witness_review.py": "47897909f227c7742e7a283f1c90cd864a404a67071913454e69fbe00cd22064",
    "data/witness-reads.json": "531d1b13d3a99b754a4611a79bd9d4eaf0bdabfb5205df904e895ba1eae3d4e0",
    "data/witness-station-scores.json": "afc6d7ffeaecf04dc654ae200de8efe958c255e98148bbff3e02200b9bc96608",
    "data/witness-faq-scores.json": "9f7e5f4a73417000efc1003b282ecee987bb6b257676802e6ba5516f202c31f1",
    "tools/witness_retrieval.py": "758734b03d355856428cb9df96e9900a41f69296d6ef0360da0b8b7bc9637d5f",
    "tools/witness_panel.py": "21be10dc33c5a261ab477b4fd6c0525ce81550dd8cf66870474f1543b4e1b957"
}


def counts(row):
    return [row[k] for k in ("valid", "suggestions", "answerable", "found", "asked", "gaps",
                             "unsupported", "recognized", "implied", "deferred")]


def audit():
    main.pinned(PINS)
    table, labels, old = search.audit()
    require(len(old) == 322, "Changed exclusions")
    for name, result in {"meaning": (8, 14, 34, 5), "text": (3, 6, 23, 4), "combined": (6, 10, 29, 5),
                         "lexical": (3, 6, 21, 5)}.items():
        row = search.tally(table, labels, name)
        require(tuple(row[k] for k in ("whole", "split", "facts", "unsupported")) == result,
                "Retrieval comparison drifted")
        print(name, row)
    summary = search.tally(table, labels, "meaning")
    require(summary["gained"] == ["W01", "W02", "W13", "W14", "W17", "W18"] and not summary["lost"]
            and summary["missing"] == ["W10.1"], "Different semantic miss")
    data = json.loads(trial.REPLAY.read_bytes())
    wrong = {k for k, item in data["stations"].items()
             if "withdrawn" in item and item["withdrawn"]["actions"][1][0] is not None}
    require(wrong == {"W04.1", "W09.1", "W15.2", "W17.1"}, "Different unsupported replacements")
    deltas = {(k, setting) for k, item in data["public"].items()
              for setting, v in item.items() if v["actions"][0] != v["actions"][1]}
    require(deltas == {("staffa.4", "rivals")}, "Different change on public questions")
    highlighted = sum(len(item["current"]["evidence"][str(j)]) == 3
                      for item in data["stations"].values()
                      if (j := item["current"]["actions"][0][0]) is not None)
    require(highlighted == 14, "Different evidence locations")
    totals = trial.run()
    expected = {
        "current": [[24,24,35,4,10,5,0,8,16,6], [24,24,35,4,10,5,0,8,16,6]],
        "withdrawn": [[0,4,0,22,22,35,4,0,0,9], [0,4,0,22,22,35,4,0,0,9]],
        "pair": [[23,24,31,0,3,1,0,2,7,7], [23,24,31,0,3,1,0,2,7,7]],
        "three": [[23,24,31,0,3,1,0,2,7,7], [23,24,31,0,3,1,0,2,7,7]],
        "rivals": [[3,11,3,14,14,29,7,2,2,9], [3,12,3,14,14,29,8,2,2,8]],
        "paired": [[26,35,34,14,17,30,7,4,9,16], [26,36,34,14,17,30,8,4,9,15]],
    }
    for name, pair in totals.items():
        require([counts(row) for row in pair] == expected[name], "Reconcile report for " + name)
    for name in ("current", "paired"):
        require(not all(trial.gate(totals[name]).values()), "Reassess release gate")
    print("Keep optional. The override failed the holdout. All recorded reads require editor confirmation.")


if __name__ == "__main__":
    audit()
