"""Recount locked suggestions, order checks and historical practice without network or models."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import linked_eval as trial, linked_transfer as transfer
from tools.fare_eval import pinned
from tools.linked_panel import require

PINS = {
    "data/linked-stations.json": "89567865fa2d21ff197f8f953ee3c7683f38f4e68ddbfc4f67e67bfc82e9bf34",
    "data/linked-scores.json": "1202a27505de5e13de663d76c6a4544b6835d2eaa303c443989585341fc29877",
    "data/linked-decisions.json": "7155eb23cc1986b6fe9aa8be0d870dccf40cd508524c40250640f5b62eb11de0",
    "data/linked-transfer-scores.json": "68215b91460d3adaad99e725a20bcd55491b614e705fd43f80e978bfe3ba4a12",
    "data/linked-transfer-decisions.json": "62a8532aefe3440fb24317ed4a6c7bf084e4b49cf8201ac8ec1ab06ef5d53284",
    "tools/linked_editor.py": "a57132086e641ec88865ed6c30d99b77396243f6f5b0fbc53daff647b80382b0",
    "tools/linked_transfer.py": "e30edde56edde2dc3e7fcbe79341f57185bd3777c1b7d5182ead865589fe8cd2",
    "tools/linked_diagnostics.py": "bce4ab06572b7b8d268aedc3b702eda65d7eb6d25ef1209583b6647f551e0961"
}


def practice_counts():
    from tools.linked_editor import practice, decide
    from tools.witness_eval import search
    table, labels, _ = search.audit()
    rows = practice()
    counts = {k: [Counter(), Counter()] for k in ("current", "withdrawn")}
    require(rows.keys() == labels.keys(), "Missing station")
    for name, (_, parts) in rows.items():
        targets = labels[name]["facts"]
        for i, (part, target) in enumerate(zip(parts, targets, strict=True), 1):
            require(list(part[1]) == list(table[f"{name}.{i}"]["meaning"][:3]), "Shortlist drift")
            for mode in counts:
                if mode == "withdrawn" and not target:
                    continue
                truth = target if mode == "current" else None
                r = decide(part, target if mode == "withdrawn" else None)
                for col, k in zip(counts[mode], (r.earlier, r.proposed), strict=True):
                    col.update(n=1, valid=int(bool(truth) and k == truth), shown=int(k is not None),
                               answerable=int(bool(truth)), gap_error=int(not truth and k is not None))
    return counts


def audit():
    pinned(PINS)
    counts, changes, omitted = trial.run()
    fields = ("n", "valid", "shown", "answerable", "recognized", "implied", "unsupported", "gaps")
    expected = {
        ("public", "primary"): (96,23,27,47,3,14,1,47),
        ("public", "controls"): (96,45,48,86,6,22,0,8),
        ("paired", "primary"): (30,15,15,25,0,5,0,5),
        ("paired", "controls"): (90,30,31,50,0,10,1,40)
    }
    require(not changes and len(omitted) == 5, "Changed initial comparison")
    for (group, setting), row in expected.items():
        for method in trial.METHODS:
            require(tuple(counts[group, setting, method][k] for k in fields) == row, "Unexpected suggestion totals")
    require(not trial.goals(counts)["public"]["primary"], "Do not promote without validating precision")
    pages, _ = trial.panel.locked()
    fingerprints = trial.panel.earlier.fingerprints
    columns = ("q", "a", "rival", "another")
    old = trial.panel.exclusions()
    initial = fingerprints(pages, columns)
    followup = fingerprints(json.loads(transfer.SOURCES.read_bytes()), columns)
    require(not (old & initial or (old | initial) & followup), "Overlap with earlier examples")
    print("Source fingerprints before, initial and additional", len(old), len(initial), len(followup))
    print("Initial goals", trial.goals(counts))
    frozen, dropped = transfer.run()
    revised = transfer.sensitivity()
    for j, (base, corrected) in enumerate(zip(frozen, revised, strict=True)):
        gained = int(j == 2)
        require((base["valid"], base["shown"], base["answerable"], base["first"],
                 base["gained_valid"], base["lost_valid"], base["first_loss"], base["first_gain"])
                == (11+gained, 12+gained, 21, 20, gained, 0, gained, gained), "Unexpected transfer scores")
        require((corrected["valid"], corrected["shown"], corrected["answerable"], corrected["first"])
                == (12+gained, 12+gained, 22, 21), "Check the separate surcharge correction")
    require(len(dropped) == 3, "Missing sensitivity result")
    print("Unchanged transfer key and separate correction verified")
    practice = practice_counts()
    require([(r["valid"], r["shown"], r["answerable"]) for r in practice["current"]]
            == [(17,18,35), (19,19,35)], "Changed station replay")
    require([(r["n"], r["gap_error"]) for r in practice["withdrawn"]]
            == [(35,1), (35,0)], "Changed withdrawal result")
    print("Practice only", practice)


if __name__ == "__main__":
    audit()
