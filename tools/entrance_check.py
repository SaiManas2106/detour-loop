"""Separate verified station locators from controlled changes of equipment identity."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import identity_cases, passage_check as check

VERSIONS = {"before": check.reader.predict_before_letters, "current": check.reader.predict}


def labels():
    prior, _ = check.audit.audit()
    for name in ("sources", "transfer", "dsb", "regions", "boundaries", "translation",
                 "passages", "confirmation"):
        check.operator_gate.screen_batch(prior, check.audit.read("assistance-" + name))
    rows = check.audit.read("assistance-entrances")
    for item, grade in zip(rows, check.operator_gate.screen_batch(prior, rows), strict=True):
        if item["review"] != grade["review"] or (item["section"] == "new") != (not grade["review"]):
            raise ValueError("Check prior exposure for " + item["id"])
    return rows


def replay(folder, rows):
    texts = dict(check.captured(folder, "entrances29.json", rows))
    weights = check.reader.load()
    return {name: check.readings(rows, texts, predict, weights) for name, predict in VERSIONS.items()}


def locations(rows, results):
    check.regional.measure(list(zip(rows, results, strict=True)))
    return {r["id"]: dict(highlighted=[any(a <= start < end <= b for a, b in result["descriptions"])
                                      for start, end in r["locations"]],
                          extras=list(result["recommendations"]),
                          false_affected=[x["id"] for x in result["affected"]])
            for r, result in zip(rows, results, strict=True)}


def challenge():
    weights = check.reader.load()
    groups = defaultdict(list)
    for row in identity_cases.cases():
        groups[row["family"]].append(row)
    report = {}
    for family, rows in groups.items():
        first, current = [[check.regional.observe(row, row["text"], fn, weights)
                           for row in rows] for fn in VERSIONS.values()]
        report[family] = dict(lost=check.regional.lost(rows, first, current))
        for name, results in zip(VERSIONS, (first, current), strict=True):
            pairs = list(zip(rows, results, strict=True))
            stats = check.regional.measure(pairs)
            errors = defaultdict(list)
            for label, obs in pairs:
                ids = set(obs["recommendations"])
                down = {r["id"] for r in obs["affected"]}
                for title, diff in (("missed", set(label["expected"]) - ids),
                                    ("extra", ids - set(label["expected"])),
                                    ("unflagged", set(label["affected"]) - set(obs["warned"])),
                                    ("false_status", down - set(label["affected"]))):
                    if diff:
                        errors[title].append([label["id"], sorted(diff)])
            report[family][name] = dict(
                counts={k: stats[k] for k in ("n", "correct", "extra", "missed", "warnings",
                                               "unflagged", "extra_affected")},
                errors=errors)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    args = parser.parse_args()
    saved = check.audit.read("assistance-entrances-results")
    rows = labels()
    if args.captures and saved["reading"] != replay(args.captures, rows):
        raise ValueError("Check station PDF capture")
    for version, readings in saved["reading"].items():
        print(version, locations(rows, readings))
    actual = challenge()
    if saved["challenge"] != actual:
        raise ValueError("ID variation results changed")
    for name in VERSIONS:
        print(name, {k: sum(f[name]["counts"][k] for f in actual.values())
                     for k in next(iter(actual.values()))[name]["counts"]})
    print("Invented only | lost prior correct links and warnings",
          sum(len(f["lost"]) for f in actual.values()))


if __name__ == "__main__":
    main()
