"""Reconcile the public field catalog and first readings with a frozen local replay."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import field_panel
from tools.priority_check import check, reader

OUT = ROOT / "data/reach.json"
FIELDS = ("passenger", "closed", "condition")
LANGUAGES = {
    "da": "Danish", "de": "German", "en": "English", "es": "Spanish", "fr": "French",
    "it": "Italian", "ja": "Japanese", "ko": "Korean", "nl": "Dutch", "no": "Norwegian",
    "pt": "Portuguese", "sv": "Swedish", "zh": "Chinese",
}
# Featured publishers have a known location. Never assign a country by language.
FEATURES = {
    "ja": ("priority/hewitt", "Japan"),
    "sv": ("nordic/sjrail", "Sweden"),
    "no": ("nordic/banenor", "Norway"),
    "de": ("multilingual/hamburg", "Germany"),
    "ko": ("multilingual/sejong", "South Korea"),
    "fr": ("multilingual/aix", "France"),
    "it": ("actions/lombardy", "Italy"),
    "zh": ("sections/cotai", "Macao"),
    "pt": ("multilingual/capao", "Brazil"),
    "da": ("nordic/aero", "Denmark"),
    "en": ("actions/madeleine", "Canada"),
    "nl": ("advice/utrecht", "Netherlands"),
    "es": ("advice/murcia", "Spain"),
}


def project(p):
    """Only derived IDs and the condition flag can leave the private evaluation."""
    passenger, closed, condition = (field_panel.prediction(p, field) for field in FIELDS)
    return [list(passenger), list(closed), condition == "yes"]


def validate(value):
    if (not isinstance(value, list) or len(value) != 3 or type(value[2]) is not bool
            or any(not isinstance(group, list) or len(group) > 32
                   or any(not isinstance(x, str) or not re.fullmatch(r"[A-Z0-9-]{1,10}", x)
                          for x in group) or sorted(set(group)) != group for group in value[:2])):
        raise ValueError("Check the two printed ID sets and condition flag")
    return value


def read(batch, suffix=""):
    return json.loads((ROOT / "data" / ("assistance-" + batch + suffix + ".json")).read_bytes())


def catalog():
    """Join by round, ID and digest. A local ID can occur in two rounds."""
    entries = field_panel.catalog()
    cases = {}
    for batch in field_panel.ROUNDS:
        report = read(batch, "-results")
        old = report.get("scores", report)["current"]
        doc = (ROOT / "docs" / (batch + "-sources.md")).read_text(encoding="utf-8").splitlines()
        for row, first in zip(read(batch), old, strict=True):
            if first["id"] != row["id"]:
                raise ValueError("Misaligned first result")
            fingerprint = row["sha256"]
            meta = entries.get(fingerprint)
            if meta is None:
                continue
            key = batch + "/" + row["id"]
            lines = [n for n, line in enumerate(doc, 1) if line.startswith("| " + row["id"] + " |")]
            if (meta["batch"] != batch or meta["key"] != row["id"] or key in cases or len(lines) != 1
                    or meta["lang"] not in LANGUAGES or row.get("lang", meta["lang"]) != meta["lang"]):
                raise ValueError("Check public source entry " + key)
            reference = [sorted(row["expected"]), sorted(row["affected"]), row["condition"]]
            cases[key] = dict(lang=meta["lang"], source=row["src"], kind=row["group"],
                              agency=row["agency"], topic=row["station"], line=lines[0],
                              reference=validate(reference), first=validate(project(first)),
                              fingerprint=fingerprint)
    if len(cases) != len(entries) or len({c["fingerprint"] for c in cases.values()}) != len(entries):
        raise ValueError("Incomplete field coverage")
    return cases


def replay(cases, folder):
    """The same December 30 reader runs on each archived, digest-checked passage."""
    weights = reader.load()
    observed = {}
    for batch, filename in field_panel.ROUNDS.items():
        labels = read(batch)
        for label, (identifier, text) in zip(labels, check.captured(folder, filename, labels), strict=True):
            key = batch + "/" + identifier
            if key in cases:
                p = check.observe(label, text, reader.predict_rotation, weights)
                observed[key] = validate(project(p))
    if observed.keys() != cases.keys():
        raise ValueError("Missing or unexpected archived inputs")
    return {"catalog": digest(cases), "readings": observed}


def digest(cases):
    # Source line numbers may move when documentation is edited.
    stable = {k: {field: value for field, value in row.items() if field != "line"}
              for k, row in cases.items()}
    return hashlib.sha256(json.dumps(stable, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def join(cases, report):
    if (set(report) != {"catalog", "readings"} or report["catalog"] != digest(cases)
            or report["readings"].keys() != cases.keys()):
        raise ValueError("Catalog or results changed. Recheck the frozen comparison.")
    return [dict(key=key, now=validate(report["readings"][key]),
                 **{k: v for k, v in row.items() if k != "fingerprint"})
            for key, row in cases.items()]


def score(rows, field):
    """Count exact fields separately from positive IDs and condition flags."""
    i = FIELDS.index(field)
    def items(value):
        return ({True} if value else set()) if field == "condition" else set(value)

    counts = dict(same_correct=0, gained=0, lost=0, still_wrong=0,
                  positive_rows=0, found=0, missed=0, extra=0, recovered=0, dropped=0)
    for row in rows:
        wanted, first, now = (items(row[k][i]) for k in ("reference", "first", "now"))
        if first == wanted:
            counts["same_correct" if now == wanted else "lost"] += 1
        else:
            counts["gained" if now == wanted else "still_wrong"] += 1
        counts["positive_rows"] += int(bool(wanted))
        counts["found"] += len(wanted & now)
        counts["missed"] += len(wanted - now)
        counts["extra"] += len(now - wanted)
        counts["recovered"] += len((now & wanted) - first)
        counts["dropped"] += len((first & wanted) - now)
    return counts


def compare(rows):
    """Keep simultaneous gains and losses on different fields visible."""
    whole = dict(same_correct=0, gained=0, lost=0, still_wrong=0)
    for r in rows:
        first = r["first"] == r["reference"]
        now = r["now"] == r["reference"]
        if first:
            whole["same_correct" if now else "lost"] += 1
        else:
            whole["gained" if now else "still_wrong"] += 1
    return dict(whole=whole, **{f: score(rows, f) for f in FIELDS})


def public():
    cases = catalog()
    rows = join(cases, json.loads(OUT.read_bytes()))
    for language, (key, _) in FEATURES.items():
        if cases[key]["lang"] != language or cases[key]["source"] != "direct":
            raise ValueError("Check featured source " + key)
    return dict(languages=LANGUAGES, features=FEATURES, rounds=len(field_panel.ROUNDS),
                comparison=compare(rows), rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path, help="Local originals for a separate, optional repeat")
    parser.add_argument("--record", action="store_true", help="Save a first comparison, never overwrite")
    args = parser.parse_args()
    if args.record and (OUT.exists() or not args.captures):
        parser.error("Recording requires the private inputs and a new output file")
    if args.captures:
        cases = catalog()
        observed = replay(cases, args.captures)
        join(cases, observed)
        if args.record:
            with OUT.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(observed, out, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
                out.write("\n")
        elif observed != json.loads(OUT.read_bytes()):
            raise ValueError("Frozen replay differs")
    rows = public()["rows"]
    for title, part in (("Field catalog", rows), ("Operator outages", [
            r for r in rows if r["kind"] == "operator-outage"])):
        print(title, len(part), dict(Counter(r["source"] for r in part)))
        for field, counts in compare(part).items():
            print(field, counts)


if __name__ == "__main__":
    main()
