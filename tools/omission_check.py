"""Replay predeclared omission edits, exact copies and the earlier Boston inputs."""
import argparse
from collections import Counter
from pathlib import Path
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import qualifier_check as bench
from tools.qualifier_check import audit, reader, regional

CUTS = {"cal-3": [(79, 135)], "pima": [(74, 128)], "southern": [(144, 169)],
        "asakura": [(0, 45), (68, 109)]}
VERSIONS = (("before", reader.predict_before_qualifiers), ("current", reader.predict_before_access))


def boston(versions=VERSIONS):
    rows, texts = [], {}
    for key, text, affected, expected in audit.cases(Counter()):
        rows.append(dict(id=key, expected=expected, affected=[affected]))
        texts[key] = text
    scores = {}
    weights = reader.load()
    for version, predict in versions:
        scores[version] = [regional.observe(r, texts[r["id"]], predict, weights) for r in rows]
    if regional.lost(rows, scores["before"], scores["current"]):
        raise ValueError("Check prior correct Boston recommendations or warnings")
    return {k: regional.measure(list(zip(rows, vals, strict=True))) for k, vals in scores.items()}


def sources():
    return (("development", bench.development(), "revision29.json"),
            ("follow-up", bench.fresh(), "qualification29.json"))


def edited(label, text):
    for a, b in reversed(CUTS[label["id"]]):
        if not (0 <= a < b < len(text)) or not text[b].isalpha():
            raise ValueError("Check deletion offset")
        text = text[:a] + text[b].upper() + text[b+1:]
    if any(n not in unicodedata.normalize("NFKC", text) for n in label["expected"]):
        raise ValueError("An intended replacement disappeared")
    return text


def replay(folder):
    weights = reader.load()
    records = []
    for group, labels, filename in sources():
        for label, (key, text) in zip(labels, bench.previous.captured(folder, filename, labels), strict=True):
            if not label["condition"]:
                continue
            draft = edited(label, text)
            row = dict(id=key, group=group, draft_sha256=audit.digest(draft))
            for version, predict in VERSIONS:
                source = predict(text, weights)
                pair = {}
                for change, wording in (("copy", text), ("cut", draft)):
                    target = predict(wording, weights)
                    d = reader.compare_draft(text, wording, source, target)
                    if not d["hold"]:
                        raise ValueError("Expected editorial review")
                    pair[change] = dict(status=d["status"], source=d["source"], draft=d["draft"],
                                        omitted=d.get("qualifier", {}).get("omitted", []))
                row[version] = pair
            records.append(row)
    return records


def verify(records):
    labels = [(name, r) for name, rows, _ in sources() for r in rows if r["condition"]]
    if set(CUTS) != {r["id"] for _, r in labels}:
        raise ValueError("Missing or surplus cases")
    counts = {}
    for (name, label), item in zip(labels, records, strict=True):
        if name != item["group"] or label["id"] != item["id"]:
            raise ValueError("Different source")
        for version, _ in VERSIONS:
            stats = counts.setdefault((name, version), dict(sources=0, caught=0, false_alarm=0))
            pair = item[version]
            for result in pair.values():
                if not set(result["omitted"]) <= set(result["source"]) & set(result["draft"]):
                    raise ValueError("Unpaired warning")
            stats["sources"] += 1
            omitted = pair["cut"]["omitted"]
            stats["caught"] += int(bool(omitted) and set(omitted) == set(label["expected"]))
            stats["false_alarm"] += int(bool(pair["copy"]["omitted"]))
    return counts


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    args = cli.parse_args()
    saved = audit.read("assistance-omissions")
    if args.captures and saved != replay(args.captures):
        raise ValueError("Check draft replay")
    for version, result in boston().items():
        print("Familiar positive cases", version, {k: result[k] for k in (
            "n", "correct", "extra", "missed", "warnings", "unflagged", "extra_affected", "control_warnings")})
    print("Omission warnings", verify(saved))
