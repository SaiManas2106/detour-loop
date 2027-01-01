"""Audit the two independent studies and replay either from saved CPU outputs and the original pages."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import sufficiency_eval as initial, replacement_eval as follow
from tools.wording_panel import require

PINS = {
    "tools/replacement_eval.py": "bc40f7c730cb09c431769450b2b9f1c261a445dc460ae83a548fd6417e2e4619",
    "data/replacement-scores.json": "922f3e7f3e98bec51bb099d480c7c2ca5c95df1b57241edef2d9bab1dc8c0226"
}


def summarize(row):
    return (row["D"], row["D"]+row["I"]+row["U"], row["answerable"], row["lost"],
            row["unsupported"], row["empty"], row["correct"], row["ask"],
            row["found"], row["indirect"], row["lost_requests"])


def audit(folder=None):
    initial.main.pinned(PINS)
    for study in (initial, follow):
        pages, key = study.locked()
        data = json.loads(study.RECORD.read_bytes())
        if folder is not None:
            current = study.calculate(study.select(pages, folder), saved=data)
            require(data == current, "A stored decision or support value changed")
        totals = study.grade(data, pages, key)
        decision = study.base.last.decision(totals)
        if study is initial:
            expected = [(61, 81, 86, 0, 15, 65, 26, 30, 7, 15, 0), (60, 77, 86, 1, 12, 65, 26, 30, 7, 15, 0)]
            differences = list(study.changes(data, key))
            require(not any(item[-1] for item in differences), "Indirect answer lost")
            require({d[:3] for d in differences} == {("se", 4, "rivals"), ("quick", 3, "rivals"),
                    ("quick", 4, "rivals"), ("sav", 5, "three"), ("sav", 5, "pair")}, "Different changes")
        else:
            expected = [(45, 65, 73, 0, 14, 62, 34, 44, 5, 16, 0), (45, 60, 73, 0, 9, 62, 39, 49, 5, 16, 0)]
            require(summarize(totals["all"]["single"]) == (93, 111, 138, 0, 10, 66, 40, 58, 10, 26, 0),
                    "All removals changed")
            require(summarize(totals["cited"]["single"]) == (2, 7, 5, 0, 3, 38, 27, 29, 2, 3, 0),
                    "Cited subset changed")
            require(totals["all"]["single"]["n"] == 210 and not totals["all"]["single"]["lost_indirect"],
                    "Incomplete or lost indirect answer")
            changed = set()
            for site, batch in data.items():
                for i, row in enumerate(batch, 1):
                    for context, removed in study.REMOVALS.items():
                        original, new = row[context]
                        if original == new:
                            continue
                        label = key["triples"][site][i-1]
                        require(row["initial"][0] == removed and new == [None, "ask", "lost_support"]
                                and all(label[j] == "I" for j in range(3) if j != removed),
                                "Unjustified new request")
                        changed.add((site, i, context))
            require(changed == {(site, i, "rivals") for site, i in
                               (("trail", 2), ("coast", 2), ("glas", 8), ("hop", 4), ("eng", 4))},
                    "Different withdrawals")
            for site in data:
                reduced = study.grade(data, pages, key, omit=site)
                gates = study.base.last.decision(reduced)
                require(gates["fewer unsupported"] and gates["all successes kept"],
                        "Site dependence changed")
        require([summarize(totals["stress"][k]) for k in ("prior", "single")] == expected, "Paired result changed")
        require(decision == {"all successes kept": study is follow, "fewer unsupported": True,
                             "suggestion precision": False, "request precision": False}, "Release gates changed")
        print(study.PANEL.name, len(data), "sites")
        for method, row in totals["stress"].items():
            print(method, initial.metrics(row))
        print("Advisory only", decision)
    return data


def example(data):
    """Explain one improvement, one preserved indirect answer and one unresolved mistake."""
    for i, description in (
        (8, "Onboard toilet. The new candidate describes a wheelchair bay."),
        (5, "Commentary available. The list of recorded languages confirms it."),
        (6, "Which languages? A count of languages leaves their names unknown."),
    ):
        row = data["glas"][i-1]
        print(description)
        for label, decision in zip(("Previous", "Safeguard"), row["rivals"], strict=True):
            j, status, _ = decision
            action = f"inspect passage {j+1}" if j is not None else status
            print(" ", label, action)
    print("Recorded Glasgow decisions after the published reply was removed. Manual review required.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path)
    parser.add_argument("--example", action="store_true")
    args = parser.parse_args()
    records = audit(args.local)
    if args.example:
        example(records)
