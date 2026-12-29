"""Separate conditions, named restrictions and instructions on identical inputs."""
import argparse
from collections import Counter
from pathlib import Path
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import window_check as previous
from tools.qualifier_cases import cases
from tools.window_check import audit, reader, regional, operator_gate


def fresh():
    history, _ = audit.audit()
    for batch in ("sources", "transfer", "dsb", "regions", "boundaries", "translation",
                  "passages", "confirmation", "entrances", "windows", "revision"):
        operator_gate.screen_batch(history, audit.read("assistance-" + batch))
    rows = audit.read("assistance-qualification")
    for label, check in zip(rows, operator_gate.screen_batch(history, rows), strict=True):
        if label["review"] != check["review"] or (label["section"] == "new") != (not check["review"]):
            raise ValueError("Check prior exposure for " + label["id"])
    return rows


def development():
    rows = previous.labels(confirm=True)
    for row in rows:
        row["condition"] = row["section"] == "conditional"
        # The availability entry was never an imperative. Preserve its original
        # score in window_check and ask about its stated role separately here.
        row["available"] = []
        if row["section"] == "availability":
            row["available"], row["expected"] = row["expected"], []
    return rows


def observe(row, text, predict, weights, *, printed_key=None):
    data = predict(text, weights)
    out = regional.observe(row, text, lambda *_: data, weights, printed_key=printed_key)
    out["conditions"] = data["condition_spans"]
    out["held"] = reader.compare(data, row["expected"])["hold"]
    out["available"] = data.get("availability", [])
    for a, b in out["conditions"]:
        if not 0 <= a < b <= len(text):
            raise ValueError("Invalid condition excerpt")
    for hit in out["available"]:
        found = unicodedata.normalize("NFKC", text[slice(*hit["span"])]).upper()
        if found != hit["id"] and not (printed_key and printed_key(found) == hit["id"]):
            raise ValueError("Check availability label")
    return out


def evaluate(rows, texts, predict):
    weights = reader.load()
    return [observe(row, texts[row["id"]], predict, weights) for row in rows]


def compare(rows, before, current):
    lost = regional.lost(rows, before, current)
    if lost:
        raise ValueError(f"Lost correct links or warnings {lost[:4]}")
    for label, prev, now in zip(rows, before, current, strict=True):
        if label["condition"] and prev["conditions"] and prev["held"] and not (now["conditions"] and now["held"]):
            raise ValueError("Lost a conditional hold")


def measure(rows, observations):
    results = regional.measure(list(zip(rows, observations, strict=True)))
    counts = {k: results[k] for k in ("n", "correct", "extra", "missed", "warnings",
                                     "unflagged", "extra_affected", "control_warnings")}
    for role in ("conditional", "available"):
        counts[role] = [0, 0, 0]  # correct, extra, missed
    for row, obs in zip(rows, observations, strict=True):
        want = set(row.get("available", []))
        got = {r["id"] for r in obs["available"]}
        counts["available"][0] += len(want & got)
        counts["available"][1] += len(got - want)
        counts["available"][2] += len(want - got)
        needed = row["condition"]
        if needed is not None:
            flagged = bool(obs["conditions"]) and obs["held"]
            counts["conditional"][0 if needed else 1] += int(flagged)
            counts["conditional"][2] += int(needed and not flagged)
    return counts


def synthetic():
    rows = list(cases())
    texts = {r["id"]: r["text"] for r in rows}
    if len(set(texts.values())) != len(rows):
        raise ValueError("Duplicate fictional case")
    before, after = [evaluate(rows, texts, p) for p in (reader.predict_before_qualifiers, reader.predict_before_access)]
    compare(rows, before, after)
    for name, result in (("initial", before), ("revised", after)):
        print("Invented", name, measure(rows, result))
    return rows, before, after


def audit_report(rows, results, folder, filename):
    if folder and results != replay(folder, rows, filename):
        raise ValueError("Check capture hashes and readings")
    compare(rows, results["before"], results["current"])
    for version, observations in results.items():
        for section in sorted({r["section"] for r in rows}):
            part = [(r, o) for r, o in zip(rows, observations, strict=True) if r["section"] == section]
            print(version, section, measure(*zip(*part)))


def replay(folder, rows, filename):
    texts = dict(previous.captured(folder, filename, rows))
    return {key: evaluate(rows, texts, pred) for key, pred in (
        ("before", reader.predict_before_qualifiers), ("current", reader.predict_before_access))}


def regression(folder):
    count, samples = previous.archived(folder, ("windows29.json", "revision29.json"))
    changes = Counter()
    weights = reader.load()
    for text in sorted(samples):
        a, b = [p(text, weights) for p in (reader.predict_before_qualifiers, reader.predict_before_access)]
        if a == b:
            continue
        changes["changed texts"] += 1
        for role in sorted(set(a) | set(b)):
            changes[role] += int(a.get(role) != b.get(role))
        for key in ("affected", "model"):
            ids = lambda r: set(r[key]) if key == "model" else {i["id"] for i in r[key]}
            changes["lost " + key] += len(ids(a) - ids(b))
            changes["added " + key] += len(ids(b) - ids(a))
    print(count, "files", len(samples), "distinct inputs", {k: v for k, v in changes.items() if v})
    if changes["lost model"] or changes["lost affected"]:
        raise ValueError("Inspect changes in archived labels")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--history", type=Path)
    cli.add_argument("--fresh", action="store_true")
    args = cli.parse_args()
    if args.fresh:
        rows = fresh()
        report = audit.read("assistance-qualification-results")
        audit_report(rows, report, args.captures, "qualification29.json")
        pairs = [(r, o) for r, o in zip(rows, report["current"], strict=True) if not r["review"]]
        operator = regional.measure(pairs)
        print("Fresh direct operator notices", operator["n"], "replacement ID precision", operator["precision"],
              "recall", operator["recall"])
    else:
        synthetic()
        audit_report(development(), audit.read("assistance-qualifiers-retest"), args.captures, "revision29.json")
    if args.history:
        regression(args.history)
