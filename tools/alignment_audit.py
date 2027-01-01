"""Reconcile the frozen fit, holdout outcomes, and separate historical station checks."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import alignment_eval as trial, fit_alignment as fit
from tools.complete_eval import require
from tools.fare_eval import pinned

PINS = {
    "tools/alignment_eval.py": "89761892306d6f81f3bded0133df38b64fd18e56d76171b62277e8e2fe881d9b",
    "tools/alignment_review.py": "9f7a3bc7cb991d99325e958f9c0b94b31c7c1f412278c9ef19749c4518ee6bad",
    "tools/alignment_panel.py": "a1dd8b0f897015144a4dfe7087ce3527b782f650a1a8df258ce5352f05faa344",
    "data/alignment-stations.json": "21973dee985075f6d25bda90f098fd905d083c8dc63f3b8aba533ef642c6308e",
    "data/alignment-scores.json": "1b85ef1e7ea2c5e36864a1e272f25f1b165475d94742226cf4efdbc2c161e62c",
    "data/alignment-decisions.json": "567a180ac0eb2e3f91b4feb48e7ad54adf7df895b1706f3630b9c7ac6792351b"
}


def stations():
    """Compare the same reading slots as the recorded study, on earlier fictional data only."""
    from tools import witness_eval as earlier, witness_retrieval as search
    from tools.alignment_review import STATIONS, check_station_file
    check_station_file()
    table, labels, _ = search.audit()
    rows = json.loads(earlier.STATION.read_bytes())
    values = json.loads(STATIONS.read_bytes())
    require(rows.keys() == values.keys(), "Missing station alignment")
    data = trial.calculate(earlier.panel.stations(),
                           {k: dict(v, alignment=values[k]) for k, v in rows.items()})
    records, changes = {}, []
    for part, tests in earlier.station_cases(table, labels).items():
        records[part] = {}
        for state, ids in tests.items():
            name, = [name for name, cut in trial.SETTINGS.items() if [i for i in range(3) if i != cut] == ids]
            row = data[part]["cases"][name]
            if row["actions"][0] != row["actions"][1]:
                changes.append((part, state))
            records[part][state] = row
    counts = earlier.score({"stations": records}, table, labels, {"triples": {}})
    return counts, changes


def separate():
    """Exclude any direct reuse of fit or development material in scored positions."""
    pages, _ = trial.panel.locked()
    excluded = trial.panel.exclusions()
    current = set()
    for b in pages["panel"].values():
        for r in b["rows"]:
            current.update(r[k] for k in ("q", "a", "rival", "another"))
    require(not current & excluded, "Cross-panel overlap")
    old = set()
    for study in fit.older:
        source = json.loads(study.PANEL.read_bytes())
        for batch in source["panel"].values():
            for r in batch["rows"]:
                old.update(r[k] for k in ("q", "a", "rival", "another"))
    require(old <= excluded, "Missing fit fingerprints")
    print("New source fingerprints", len(current), "earlier", len(excluded), "overlap", len(current & excluded))


def audit():
    pinned(PINS)
    fit.reproduce()
    separate()
    _, key = trial.panel.locked()
    data = json.loads(trial.RESULT.read_bytes())
    totals, changes = trial.totals(data, key)
    require(not changes and totals["all"][0]["n"] == 212, "Unexpected decision change")
    expected = dict(n=106, valid=42, suggestions=52, answerable=61, found=31, asked=40, gaps=43,
                    unsupported=6, recognized=6, implied=19, deferred=14)
    require(all(all(row[k] == v for k, v in expected.items()) for row in totals["paired"]),
            "Recheck the primary comparison")
    require(trial.goals(totals) == dict(precision=False, requests=False, fewer_errors=False,
            preserved=True, indirect=False, all_preserved=True), "Different release decision")
    print("New public questions", expected)
    prior, changed = stations()
    require(set(changed) == {("W04.1", "withdrawn"), ("W09.1", "withdrawn"), ("W10.2", "current"),
                            ("W13.2", "current"), ("W17.1", "withdrawn")}, "Different historical changes")
    require([x["unsupported"] for x in prior["withdrawn"]] == [4,1] and
            [x["valid"] for x in prior["current"]] == [24,24] and
            prior["current"][1]["lost_recognized"] == prior["current"][1]["gained_recognized"] == 1,
            "Check individual indirect losses")
    print("Earlier fictional regressions", changed)


if __name__ == "__main__":
    audit()
