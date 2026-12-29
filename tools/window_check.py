"""Check both complete bulletins and prelabelled, non-independent work phases."""
import argparse
from pathlib import Path
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.passage_check import captured, reader, regional, operator_gate, audit


def labels():
    prior, _ = audit.audit()
    for name in ("sources", "transfer", "dsb", "regions", "boundaries", "translation",
                 "passages", "confirmation", "entrances"):
        operator_gate.screen_batch(prior, audit.read("assistance-" + name))
    rows = audit.read("assistance-windows")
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    args = parser.parse_args()
    rows = labels()
    first = audit.read("assistance-windows-first")
    if args.captures and first != replay(args.captures, rows, reader.predict):
        raise ValueError("Check the first readings and source digests")
    stats(rows, first, first)
