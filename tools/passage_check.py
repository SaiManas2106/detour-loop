"""Replay location cues and equipment references without treating them as one task."""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import assistance_review as reader
from tools import operator_gate, prose_audit as audit, regional_check as regional


def labels():
    prior, _ = audit.audit()
    for name in ("sources", "transfer", "dsb", "regions", "boundaries", "translation"):
        operator_gate.screen_batch(prior, audit.read("assistance-" + name))
    rows = audit.read("assistance-passages")
    for item, grade in zip(rows, operator_gate.screen_batch(prior, rows), strict=True):
        if item["review"] != grade["review"] or (item["section"] == "new") != (not grade["review"]):
            raise ValueError("Check prior exposure for " + item["id"])
    return rows


def captured(folder, filename, rows):
    inputs = json.loads((folder / filename).read_bytes())
    for src, label in zip(inputs, rows, strict=True):
        t = src["text"]
        if (src["id"] != label["id"] or audit.digest(t) != label["sha256"]
                or audit.role_audit.fingerprint(dict(text=t)) != label["normalized"]):
            raise ValueError("Check source " + label["id"])
        yield label["id"], t


def kent(first, second, predict, weights):
    versions = {"sea-2": first, "st-kent": second}
    comparisons = []
    for left, text in versions.items():
        source = predict(text, weights)
        for right, other in versions.items():
            proposal = re.search(r"Please use elevator ([0-9]+)\b.*", other)
            if not proposal:
                raise ValueError("Check numbered Kent directions")
            wording, key = proposal[0], proposal[1]
            target = predict(wording, weights)
            decision = reader.compare_draft(text, wording, source, target)
            comparisons.append(dict(source=left, draft=right, number=key,
                                    printed=bool(re.search(r"\belevator " + key + r"\b", text, re.I)),
                                    status=decision["status"], blocked=decision["blocked"]))
    return comparisons


def replay(folder, rows, predict):
    weights = reader.load()
    texts = dict(captured(folder, "passages29.json", rows))
    before = dict(captured(folder, "regional29.json", audit.read("assistance-regions")))
    results = []
    for label in rows:
        t = texts[label["id"]]
        result = regional.observe(label, t, predict, weights)
        result["descriptions"] = predict(t, weights)["description_spans"]
        if any(not 0 <= a < b <= len(t) for a, b in result["descriptions"]):
            raise ValueError("Check highlight bounds")
        results.append(result)
    return dict(results=results, kent=kent(before["sea-2"], texts["st-kent"], predict, weights))


def covered(rows, results):
    matches = []
    for label, item in zip(rows, results, strict=True):
        if label["id"] != item["id"]:
            raise ValueError("Check locator pairing")
        if label["locator"]:
            start, end = label["locator"]
            if any(a <= start < end <= b for a, b in item["descriptions"]):
                matches.append(item["id"])
    return matches


def decisions(rows):
    expected = {(a, b) for a in ("sea-2", "st-kent") for b in ("sea-2", "st-kent")}
    if len(rows) != len(expected) or {(r["source"], r["draft"]) for r in rows} != expected:
        raise ValueError("Missing or repeated source and draft pair")
    totals = {}
    for method in ("printed", "desk"):
        changes = controls = caught = false = 0
        for row in rows:
            different = row["source"] != row["draft"]
            flag = (not row["printed"] if method == "printed" else
                    row["status"] == "hold" and row["number"] in row["blocked"])
            if different:
                changes += 1
                caught += flag
            else:
                controls += 1
                false += flag
        totals[method] = dict(changes=changes, caught=caught, controls=controls, false=false)
    return totals


def report(rows, record):
    summary = regional.summarize(rows, record["results"])
    for key, stats in summary.items():
        r = stats["all"]
        print(key, r["n"], "correct, extra, missed", r["correct"], r["extra"], r["missed"],
              "warnings", r["warnings"], "missed", r["unflagged"], "false", r["extra_affected"])
    print("Covered locations", covered(rows, record["results"]))
    print("Kent", decisions(record["kent"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--current", action="store_true")
    args = parser.parse_args()
    rows = labels()
    first = audit.read("assistance-passages-first")
    record = audit.read("assistance-passages-retest") if args.current else first
    predict = reader.predict if args.current else reader.predict_before_letters
    if args.captures and record != replay(args.captures, rows, predict):
        raise ValueError("First reading changed")
    if (regional.lost(rows, first["results"], record["results"])
            or set(covered(rows, first["results"])) - set(covered(rows, record["results"]))):
        raise ValueError("Lost a correct reference, warning or location")
    report(rows, record)
