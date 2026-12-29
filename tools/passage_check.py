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


def labels(confirm=False):
    prior, _ = audit.audit()
    for name in ("sources", "transfer", "dsb", "regions", "boundaries", "translation"):
        operator_gate.screen_batch(prior, audit.read("assistance-" + name))
    rows = audit.read("assistance-passages")
    if confirm:
        operator_gate.screen_batch(prior, rows)
        rows = audit.read("assistance-confirmation")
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


def readings(rows, texts, predict, weights):
    results = []
    for label in rows:
        t = texts[label["id"]]
        result = regional.observe(label, t, predict, weights)
        result["descriptions"] = predict(t, weights)["description_spans"]
        if any(not 0 <= a < b <= len(t) for a, b in result["descriptions"]):
            raise ValueError("Check highlight bounds")
        results.append(result)
    return results


def replay(folder, rows, predict):
    weights = reader.load()
    texts = dict(captured(folder, "passages29.json", rows))
    before = dict(captured(folder, "regional29.json", audit.read("assistance-regions")))
    results = readings(rows, texts, predict, weights)
    return dict(results=results, kent=kent(before["sea-2"], texts["st-kent"], predict, weights))


def confirmation(folder, rows):
    texts = dict(captured(folder, "confirmation29.json", rows))
    weights = reader.load()
    return {name: readings(rows, texts, predict, weights) for name, predict in
            (("before", reader.predict_before_letters), ("current", reader.predict))}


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


def check_confirmation(folder):
    rows = labels(confirm=True)
    record = audit.read("assistance-confirmation-results")
    if folder and record != confirmation(folder, rows):
        raise ValueError("Check frozen follow-up against private captures")
    for version in ("before", "current"):
        observed = record[version]
        stats = regional.measure(list(zip(rows, observed, strict=True)))
        print(version, "IDs correct, extra, missed", stats["correct"], stats["extra"], stats["missed"],
              "warnings, missed, false", stats["warnings"], stats["unflagged"], stats["extra_affected"],
              "locations", covered(rows, observed))
    if (regional.lost(rows, record["before"], record["current"]) or
            set(covered(rows, record["before"])) - set(covered(rows, record["current"]))):
        raise ValueError("Check regression on the five fresh readings")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--current", action="store_true")
    mode.add_argument("--confirmation", action="store_true")
    args = parser.parse_args()
    if args.confirmation:
        check_confirmation(args.captures)
        sys.exit()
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
