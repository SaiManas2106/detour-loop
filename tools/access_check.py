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

VERSIONS = (("before", reader.predict_before_access), ("current", reader.predict))


def normalized(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def printed_key(value):
    # The existing language model canonicalizes K-08 to K08, but 1-08 stays intact.
    return re.sub(r"(?<=[A-Z])-(?=\d)", "", value)


def earlier():
    rows = previous.fresh()
    for r in rows:
        r["locations"] = ["platforms 5A to 6A"] if r["id"] == "southern" else []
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
    return differences
