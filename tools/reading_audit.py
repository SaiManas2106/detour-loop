"""Audit manual ranking, separately from automatic evidence decisions."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import reading_eval as trial
from tools.fare_eval import pinned
from tools.complete_eval import require

PINS = {
    "tools/reading_eval.py": "67e5976d17ab00b34041d153f47195482e379831d3524fdd0845d835c1d0f24e",
    "tools/reading_panel.py": "2a97ebab55dce531318a4762e6585cccc27f04ec3b07ac0b33a3444076f6d2a7",
    "tools/manual_crosscheck.py": "71f9358d73c056d405334e19836ad1ee965f5d7176cd4ae47c51e71d54d85148",
    "data/reading-order-scores.json": "ed1a0021acbb60e071e124c69346d0d7fc491af9443cfb0014dce1733d9133ad",
    "data/reading-order-decisions.json": "5459f2afb0a6cd97e8ff4b16d632bd53078f109fdbbd639e78863f693eec1d2e"
}

COLUMNS = ("n", "valid", "shown", "answerable", "recognized", "implied", "unsupported", "gaps",
           "lost_valid", "gained_valid", "lost_recognized", "gained_recognized")


def counts(results):
    return {f"{mode}.{setting}": [[x[k] for k in COLUMNS] for x in results[mode, setting]]
            for mode in ("first", "threshold") for setting in ("paired", "all")}


def audit():
    pinned(PINS)
    pages, key = trial.panel.locked()
    data = json.loads(trial.RESULT.read_bytes())
    totals, changes = trial.totals(data, key)
    expected = {
        "first.paired": [[80,44,80,45,11,14,33,33,0,0,0,0],[80,44,80,45,12,14,33,33,1,1,0,1]],
        "first.all": [[160,118,160,123,23,28,33,33,0,0,0,0],[160,120,160,123,24,28,33,33,1,3,0,1]],
        "threshold.paired": [[80,28,31,45,7,14,3,33,0,0,0,0],[80,33,36,45,8,14,3,33,0,5,0,1]],
        "threshold.all": [[160,76,79,123,13,28,3,33,0,0,0,0],[160,91,94,123,16,28,3,33,0,15,0,3]],
    }
    require(counts(totals) == expected, "Review the recorded ranking results")
    earlier = trial.panel.exclusions()
    current = {row[k] for b in pages["panel"].values() for row in b["rows"]
               for k in ("q","a","rival","another")}
    require(not earlier & current, "Repeated fingerprint")
    print("New source fingerprints", len(current), "earlier", len(earlier), "overlap", len(current & earlier))
    print("Reading order changes across settings", len(changes))
    print("Ranking release criteria", trial.goals(totals))


if __name__ == "__main__":
    audit()
