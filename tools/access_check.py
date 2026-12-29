"""Check exact alternatives, restricted access and lift locations independently."""
import argparse
from collections import Counter
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import access_cases, qualifier_check as previous, omission_check
from tools.qualifier_check import audit, reader, regional, operator_gate
from tools.window_check import captured, archived

VERSIONS = (("before", reader.predict_before_access), ("current", reader.predict_before_purpose))


def normalized(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def printed_key(value):
    # A model candidate can also join two printed alphanumeric labels. Verify
    # the exact span even for errors. Scoring still uses the unmodified model ID.
    if re.fullmatch(r"[A-Z]{1,5}\d{1,5}-[A-Z]{1,5}\d{1,5}", value):
        return value.replace("-", "")
    # Keep numeric compounds intact. The reader prints K-08 and CR 79 as K08 and CR79.
    return re.sub(r"(?<!\w)([A-Z]{1,5})[- ](?=\d)", r"\1", value)


def earlier():
    rows = previous.fresh()
    for r in rows:
        r["locations"] = ["platforms 5A to 6A"] if r["id"] == "southern" else []
    return rows


def fresh():
    known, _ = audit.audit()
    for batch in ("sources", "transfer", "dsb", "regions", "boundaries", "translation",
                  "passages", "confirmation", "entrances", "windows", "revision", "qualification"):
        operator_gate.screen_batch(known, audit.read("assistance-" + batch))
    rows = audit.read("assistance-access")
    for label, check in zip(rows, operator_gate.screen_batch(known, rows), strict=True):
        if label["review"] != check["review"] or (label["section"] == "new") != (not check["review"]):
            raise ValueError("Check prior exposure for " + label["id"])
    return rows


def reading(label, text, predict, weights):
    data = predict(text, weights)
    out = previous.observe(label, text, lambda *_: data, weights, printed_key=printed_key)
    out["locations"] = []
    for item in data.get("access_points", []):
        a, b = item["place"]
        if not 0 <= a < b <= len(text):
            raise ValueError("Check location span")
        out["locations"].append(dict(span=[a, b], digest=audit.digest(normalized(text[a:b]))))
    return out


def measure(rows, observations):
    counts = previous.measure(rows, observations)
    places = [0, 0, 0]
    for row, obs in zip(rows, observations, strict=True):
        expected = {audit.digest(normalized(s)) for s in row["locations"]}
        got = {p["digest"] for p in obs["locations"]}
        places[0] += len(expected & got)
        places[1] += len(got - expected)
        places[2] += len(expected - got)
    counts["locations"] = places
    return counts


def observe(rows, texts):
    weights = reader.load()
    return {name: [reading(row, texts[row["id"]], predict, weights) for row in rows]
            for name, predict in VERSIONS}


def replay(folder, rows, filename):
    return observe(rows, dict(captured(folder, filename, rows)))


def synthetic():
    rows = list(access_cases.cases())
    results = observe(rows, {r["id"]: r["text"] for r in rows})
    return rows, results


def report(rows, results, name):
    previous.compare(rows, results["before"], results["current"])
    for version, observations in results.items():
        if [r["id"] for r in rows] != [o["id"] for o in observations]:
            raise ValueError("Unpaired source")
        print(name, version, measure(rows, observations))


def history(folder):
    files, samples = archived(folder, ("windows29.json", "revision29.json", "qualification29.json"))
    changes = Counter()
    differences = []
    weights = reader.load()
    for text in sorted(samples):
        a, b = [predict(text, weights) for _, predict in VERSIONS]
        if a == b:
            continue
        changes["changed texts"] += 1
        for key in ("model", "affected"):
            def ids(row):
                return set(row[key]) if key == "model" else {i["id"] for i in row[key]}
            for direction, delta in (("lost", ids(a) - ids(b)), ("added", ids(b) - ids(a))):
                changes[direction + " " + key] += len(delta)
                if delta and direction == "lost":
                    differences.append((audit.digest(text), key, sorted(delta)))
        if set(map(tuple, a["condition_spans"])) - set(map(tuple, b["condition_spans"])):
            changes["lost conditions"] += 1
    print(files, "files", len(samples), "distinct inputs", dict(changes))
    if changes["lost conditions"]:
        raise ValueError("Review removed conditions")
    return differences


def omissions(folder):
    results = []
    labels = {row["id"]: row for row in earlier()}
    weights = reader.load()
    for group, rows, filename in omission_check.sources():
        for label, (key, text) in zip(rows, captured(folder, filename, rows), strict=True):
            if not label["condition"]:
                continue
            draft = omission_check.edited(label, text)
            row = dict(id=key, group=group, draft_sha256=audit.digest(draft))
            for name, predict in VERSIONS:
                src = predict(text, weights)
                for change, wording in (("copy", text), ("cut", draft)):
                    target = predict(wording, weights)
                    d = reader.compare_draft(text, wording, src, target)
                    ids = d.get("qualifier", {}).get("omitted", [])
                    places = d.get("places", {}).get("omitted", [])
                    if not d["hold"] or not set(ids) <= set(d["source"]) & set(d["draft"]):
                        raise ValueError("Check draft evidence")
                    expected = sorted(label["expected"])
                    locations = sorted(normalized(s) for s in labels.get(key, {}).get("locations", []))
                    row[name + "_" + change] = dict(ids=ids, places=places,
                        detected=bool(ids or places) and ids == expected and places == locations)
            results.append(row)
    if {r["id"] for r in results} != set(omission_check.CUTS):
        raise ValueError("Missing or surplus omission cases")
    return results


def audit_report(rows, results, folder, filename):
    if folder and results != replay(folder, rows, filename):
        raise ValueError("Check captures and readings")
    for section in sorted({r["section"] for r in rows}):
        part = [i for i, row in enumerate(rows) if row["section"] == section]
        report([rows[i] for i in part],
               {k: [values[i] for i in part] for k, values in results.items()}, section)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--history", type=Path)
    cli.add_argument("--fresh", action="store_true")
    args = cli.parse_args()
    if args.fresh:
        rows = fresh()
        results = audit.read("assistance-access-results")
        audit_report(rows, results, args.captures, "access29.json")
        subset = [(r, o) for r, o in zip(rows, results["current"], strict=True) if not r["review"]]
        if subset:
            scores = regional.measure(subset)
            print("Fresh direct operator notices", scores["n"], "replacement ID precision", scores["precision"],
                  "recall", scores["recall"])
    else:
        report(*synthetic(), "Invented")
        rows = earlier()
        results = audit.read("assistance-access-retest")
        report(rows, results, "Earlier")
        if args.captures and replay(args.captures, rows, "qualification29.json") != results:
            raise ValueError("Check earlier readings")
        saved = audit.read("assistance-access-omissions")
        if args.captures and saved != omissions(args.captures):
            raise ValueError("Check omission evidence")
        for version, counts in omission_check.boston(VERSIONS).items():
            print("Boston", version, counts["correct"], "correct", counts["warnings"], "warnings")
            print("Omission warnings", version, sum(r[version + "_cut"]["detected"] for r in saved),
                  "copy alarms", sum(bool(r[version + "_copy"]["ids"] or r[version + "_copy"]["places"])
                                     for r in saved))
    if args.history:
        known_error = next(r for r in earlier() if r["id"] == "dupont")
        if history(args.history) != [(known_error["sha256"], "model", known_error["available"])]:
            raise ValueError("Inspect changes to prior recommendations and warnings")
