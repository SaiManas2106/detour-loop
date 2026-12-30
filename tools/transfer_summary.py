"""Audit how much of each first-pass improvement survives dropping any one publisher."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.actions_check import audit, check, unseen
from tools.field_panel import ROUNDS


def counts(rows, predictions, key):
    scores = check.measure(rows, predictions)
    if key == "conditions":
        return tuple(scores["conditional"])
    return scores["correct"], scores["extra"], scores["missed"]


def difference(pairs, field):
    if not pairs:
        raise ValueError("Empty evaluation")
    rows, old, new = zip(*pairs)
    a, b = [counts(rows, p, field) for p in (old, new)]
    if not a[0]+a[2] == b[0]+b[2]:
        raise ValueError("Denominator changed")
    return b[0]-a[0], b[1]-a[1]


def audit_first():
    owners, patterns, fingerprints = set(), set(), set()
    for name in ROUNDS:
        rows = check.fresh(**{("assistance" if name == "actions" else name): True})
        observed = audit.read("assistance-" + name + "-results")
        observed = observed.get("scores", observed)
        data = []
        for r, a, b in zip(rows, observed["before"], observed["current"], strict=True):
            if not r["id"] == a["id"] == b["id"]:
                raise ValueError("Mismatched first readings")
            if not unseen(r):
                continue
            publisher = check.operator_gate.key(r["agency"])
            if publisher in owners or r["pattern"] in patterns or r["normalized"] in fingerprints:
                raise ValueError("Check prior exposure")
            owners.add(publisher)
            patterns.add(r["pattern"])
            fingerprints.add(r["normalized"])
            if set(r["expected"]) & set(r["affected"]):
                print(name, r["id"], "rotating roles, excluded from single-phase scores")
                continue
            data.append((r, a, b))
        print(name, len(data), "distinct publishers with comparable roles")
        for field in ("IDs", "conditions"):
            direct = [p for p in data if p[0]["src"] == "direct"]
            dropped = [difference(data[:i]+data[i+1:], field) for i in range(len(data))]
            print(field, "change in (correct, extra)", difference(data, field),
                  "direct only", difference(direct, field),
                  "after dropping one publisher", min(dropped), "to", max(dropped))
    print(len(owners), "distinct issuers. Counts are separate comparisons, not a pooled accuracy.")


if __name__ == "__main__":
    audit_first()
