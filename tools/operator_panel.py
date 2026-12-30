"""Blind local re-reading of source passages. Never export votes to the demo."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import field_panel as panel, frozen_operators as operators, panel as pilot, street_review as street
from tools import transit_cabins as cabins, scope_review as scope, valencia_review as valencia

field, lamp = operators.field, operators.lamp
PACKETS = (field, operators, cabins, street, scope, valencia, lamp)


def check_pilot():
    """Compare every possible consensus subset without reading a single volunteer code."""
    original = pilot.frozen()
    notices = json.loads((ROOT / "data" / "real-whole.json").read_bytes())
    weights = field.p.reader.load()
    same = sum(set(field.p.reader.predict(notices[i]["text"], weights)["model"]) == original[key]
               for i, key, _ in pilot.volunteer.ITEMS)
    return same, len(original)


def catalog():
    items = {}
    for batch, labels, name in (("transfer", field.LABELS, field.FILENAME),
                                ("operators", operators.LABELS, operators.FILENAME),
                                ("cabins", cabins.LABELS, cabins.FILENAME),
                                ("street", street.LABELS, street.FILENAME),
                                ("scope", scope.LABELS, scope.FILENAME),
                                ("valencia", valencia.LABELS, valencia.FILENAME),
                                ("Boston", lamp.LABELS, "lamp-wording.json")):
        for row in json.loads(labels.read_bytes()):
            h = row.get("sha256") or row["digest"]
            if h in items:
                raise ValueError("Check repeated source versions")
            items[h] = dict(batch=batch, lang=row.get("lang", "en"), file=name, key=row["id"])
    return items


def form():
    template = (ROOT / "web" / "field-review.html").read_text(encoding="utf-8")
    safe = json.dumps(catalog(), sort_keys=True).replace("<", r"\u003c")
    return template.replace("/*CATALOG*/{}", safe).replace("/*VERSION*/''", json.dumps(panel.VERSION))


def outputs():
    """Load predictions only after the two forms and independence check pass."""
    readings = {}
    # Compare the same two releases across packets. The first 16 are a familiar retest.
    for group, labels, result in (("retest", field.LABELS, cabins.LABELS.with_name("document-retest.json")),
                                  ("second", operators.LABELS, operators.RESULTS),
                                  ("municipal", cabins.LABELS, cabins.RESULTS),
                                  ("street", street.LABELS, street.RESULTS)):
        packet = json.loads(result.read_bytes())
        for row in json.loads(labels.read_bytes()):
            item = packet[row["id"]]
            if item["digest"] != row["sha256"]:
                raise ValueError("Wrong result version")
            readings[row["sha256"]] = (group + " / " + field.group(row), item["readings"])
    cases = json.loads(scope.LABELS.read_bytes())
    packet = scope.verify(cases, json.loads(scope.RESULTS.read_bytes()))
    for row in cases:
        readings[row["sha256"]] = (scope.group(row), packet[row["id"]]["readings"])
    cases = json.loads(valencia.LABELS.read_bytes())
    packet = valencia.verify(cases, json.loads(valencia.RESULTS.read_bytes()))
    for row in cases:
        readings[row["sha256"]] = ("Valencia / " + field.group(row), packet[row["id"]]["readings"])
    for row in json.loads(lamp.RESULTS.read_bytes()):
        readings[row["digest"]] = ("Boston", {v: {"passenger": row[v]} for v in operators.VERSIONS})
    return readings


def tally(sheets, *, independent=False, score=False):
    items = catalog()
    if not 1 <= len(sheets) <= 2:
        raise ValueError("Supply one or two sets of judgments")
    for s in sheets:
        panel.validate(s, items)
    if any(len({s[attr] for s in sheets}) != len(sheets) for attr in ("slot", "session")):
        raise ValueError("Use separate sessions and reader positions")
    if score and (not independent or len(sheets) != 2):
        raise ValueError("Confirm two independent reviews first")
    results = outputs() if score else {}
    sides = {r["sha256"]: r.get("alternate_side", "none") for r in street.locked()} if score else {}
    coverage, report = {}, {}
    for h, meta in items.items():
        votes = [s["answers"][h] for s in sheets if h in s["answers"]]
        counts = coverage.setdefault(meta["lang"], Counter(absent=0, one_only=0, paired=0))
        counts[("absent", "one_only", "paired")[len(votes)]] += 1
        if not score or len(votes) != 2:
            continue
        group, versions = results[h]
        cohort = report.setdefault(group, {k: Counter(agree=0, unsure=0, conflict=0) for k in panel.FIELDS})
        if meta["batch"] == "street":
            cohort.setdefault("side", Counter(agree=0, unsure=0, conflict=0, matches_reference=0))
        for column, bucket in cohort.items():
            a, b = [v[column] for v in votes]
            if "?" in (a, b):
                bucket["unsure"] += 1
                continue
            role = {"closed": "affected", "passenger": "passenger"}.get(column)
            if role:
                a, b = panel.ids(a), panel.ids(b)
            if a != b:
                bucket["conflict"] += 1
                continue
            bucket["agree"] += 1
            if column == "side":
                bucket["matches_reference"] += int(a == sides[h])
            if column == "decision":
                bucket[a] += 1
            if role and role in versions["current"]:
                for version, out in versions.items():
                    expected, got = set(a), set(out[role])
                    bucket[version + "_exact"] += int(expected == got)
                    bucket[version + "_correct"] += len(expected & got)
                    bucket[version + "_extra"] += len(got - expected)
                    bucket[version + "_missed"] += len(expected - got)
                bucket["lost"] += len((set(versions["before"][role]) & set(a))
                                      - set(versions["current"][role]))
    if score and not report:
        raise ValueError("No passages reviewed in common")
    return dict(coverage=coverage, agreements=report if score else None)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--score", type=Path, nargs=2)
    mode.add_argument("--coverage", type=Path, nargs="+")
    cli.add_argument("--independent", action="store_true")
    args = cli.parse_args()
    if args.coverage or args.score:
        try:
            sheets = [json.loads(p.read_text(encoding="utf-8-sig"), object_pairs_hook=panel.unique)
                      for p in (args.score or args.coverage)]
            print(json.dumps(tally(sheets, independent=args.independent, score=bool(args.score)), indent=2))
        except (OSError, ValueError, TypeError, KeyError):
            cli.error("Check private form files, matching passages and independent sessions")
    else:
        dest = ROOT / "artifacts" / "Operator-review.html"
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(form(), encoding="utf-8", newline="\n")
        print(len(catalog()), "source versions in blank form", dest.name)
        print("DL1 same predictions / total, no responses read", check_pilot())
