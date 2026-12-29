"""Check both complete bulletins and prelabelled, non-independent work phases."""
import argparse
from pathlib import Path
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.passage_check import captured, reader, regional, operator_gate, audit


def labels(confirm=False):
    prior, _ = audit.audit()
    for name in ("sources", "transfer", "dsb", "regions", "boundaries", "translation",
                 "passages", "confirmation", "entrances"):
        operator_gate.screen_batch(prior, audit.read("assistance-" + name))
    rows = audit.read("assistance-windows")
    if confirm:
        operator_gate.screen_batch(prior, rows)
        rows = audit.read("assistance-revision")
    for item, grade in zip(rows, operator_gate.screen_batch(prior, rows), strict=True):
        if item["review"] != grade["review"] or (item["section"] == "new") != (not grade["review"]):
            raise ValueError("Check prior exposure for " + item["id"])
    return rows


def clauses(item):
    for number, window in enumerate(item.get("windows", []), 1):
        yield dict(id=f'{item["id"]}-{number}', expected=[window["use"]],
                   affected=[window["closed"]], span=window["span"])


def replay(folder, rows, predict):
    weights = reader.load()
    observed, diagnostic = [], []
    for item, (_, text) in zip(rows, captured(folder, "windows29.json", rows), strict=True):
        report = regional.observe(item, text, predict, weights)
        report["windows"] = predict(text, weights).get("work_windows", [])
        for window in report["windows"]:
            a, b = window["span"]
            if not 0 <= a < b <= len(text):
                raise ValueError("Check work window")
            for role in ("closed", "use"):
                start, end = window[role + "_span"]
                if not a <= start < end <= b or unicodedata.normalize("NFKC", text[start:end]) != window[role]:
                    raise ValueError("Incorrect evidence in " + item["id"])
        observed.append(report)
        for part in clauses(item):
            start, end = part["span"]
            diagnostic.append(regional.observe(part, text[start:end], predict, weights))
    return dict(documents=observed, clauses=diagnostic)


def assignments(rows, readings):
    expected, found = set(), set()
    for label, obs in zip(rows, readings, strict=True):
        if label["id"] != obs["id"]:
            raise ValueError("Wrong pairing")
        for w in label.get("windows", []):
            expected.add((label["id"], w["span"][0], w["closed"], w["use"]))
        for w in obs["windows"]:
            owners = [x["span"][0] for x in label.get("windows", [])
                      if x["span"][0] <= w["span"][0] < w["span"][1] <= x["span"][1]]
            found.add((label["id"], owners[0] if len(owners) == 1 else -1, w["closed"], w["use"]))
    return len(expected & found), len(found - expected), len(expected - found)


def stats(rows, first, current):
    parts = [piece for item in rows for piece in clauses(item)]
    for name, group in (("documents", rows), ("clauses", parts)):
        if regional.lost(group, first[name], current[name]):
            raise ValueError("Lost an existing association or warning")
        result = regional.measure(list(zip(group, current[name], strict=True)))
        print(name, {k: result[k] for k in ("n", "correct", "extra", "missed", "warnings",
                                          "unflagged", "extra_affected", "control_warnings")})
    print("Within document, closed-to-alternative assignments correct, extra, missing",
          assignments(rows, current["documents"]))


def follow_up(folder, rows, predict):
    readings = []
    weights = reader.load()
    for label, (_, text) in zip(rows, captured(folder, "revision29.json", rows), strict=True):
        record = regional.observe(label, text, predict, weights)
        data = predict(text, weights)
        record["conditions"] = data["condition_spans"]
        if label["section"] == "conditional":
            record["hold"] = reader.compare(data, label["expected"])["hold"]
        readings.append(record)
    return readings


def confirmation(folder):
    rows = labels(confirm=True)
    report = audit.read("assistance-revision-results")
    if regional.lost(rows, report["before"], report["current"]):
        raise ValueError("Check prior correct links and warnings")
    for name, predict in (("before", reader.predict_before_windows), ("current", reader.predict_before_qualifiers)):
        if folder and report[name] != follow_up(folder, rows, predict):
            raise ValueError("Confirm the source and reading for " + name)
        for key, group in regional.summarize(rows, report[name]).items():
            print(name, key, {k: group["all"][k] for k in (
                "n", "correct", "extra", "missed", "warnings", "unflagged",
                "extra_affected", "control_warnings")})
        for item, obs in zip(rows, report[name], strict=True):
            if item["section"] == "conditional":
                print(name, item["id"], "marked condition", bool(obs["conditions"]), "hold", obs["hold"])


def archived(folder, extra=()):
    """Private, offline snapshot comparison. No text or participant output."""
    import json

    # Only the historical notice collections. One vote per text, no scores
    # inferred from unlabeled rows and no new works examples included here.
    paths = []
    for pattern in ("outage*/*/blind.json", "outage*/*/rows.json", "operator9/*/blind.json",
                    "operator9/*/rows.json", "dec28*/rows.json", "step8operator/rows.json"):
        paths.extend(sorted(folder.glob(pattern)))
    paths.extend(folder / (name + ".json") for name in (
        "context-development", "context-transfer", "controls18", "copy-confirm", "copy-sources",
        "location-holdout", "location-probe", "location-verify", "roles29", "steps28",
        "dsb29", "jp-transfer29", "assistance29", "confirmation29", "entrances29",
        "passages29", "regional29", "transfer29", "kaohsiung29"))
    paths.extend(folder / name for name in extra)
    examples = set()
    for path in paths:
        items = json.loads(path.read_bytes())
        if not isinstance(items, list):
            raise ValueError(f"Check collection {path.name}")
        for item in items:
            text = item if isinstance(item, str) else item.get("text")
            if not isinstance(text, str) or not text.strip() or len(text) > 16000:
                raise ValueError(f"Check input in {path.name}")
            examples.add(text)
    return len(paths), examples


def regression(folder):
    from collections import Counter

    count, examples = archived(folder)
    weights = reader.load()
    changes = Counter()
    for text in sorted(examples):
        before = reader.predict_before_windows(text, weights)
        after = reader.predict_before_qualifiers(text, weights)
        for key in before.keys() | after.keys():
            if before.get(key) != after.get(key):
                changes[key] += 1
    print(count, "archived files,", len(examples), "distinct earlier texts, field changes", dict(changes))
    if changes:
        raise ValueError("Check differences on the earlier captures before release")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--current", action="store_true")
    mode.add_argument("--confirmation", action="store_true")
    parser.add_argument("--history", type=Path, help="Compare prior local, private notice snapshots")
    args = parser.parse_args()
    if args.confirmation:
        confirmation(args.captures)
        if args.history:
            regression(args.history)
        sys.exit(0)
    rows = labels()
    first = audit.read("assistance-windows-first")
    selected = audit.read("assistance-windows-retest") if args.current else first
    predict = reader.predict_before_qualifiers if args.current else reader.predict_before_windows
    if args.captures and selected != replay(args.captures, rows, predict):
        raise ValueError("Check the readings and source digests")
    stats(rows, first, selected)
    if args.history:
        regression(args.history)
