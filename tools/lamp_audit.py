"""Verify the frozen historical wording audit. Raw LAMP passages stay local."""
import argparse
import json
from math import comb
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import lamp_wording as lamp, relation_field as field, relation_study as study

LABELS = field.gate.DATA / "relations" / "lamp-labels.json"
RESULTS = LABELS.with_name("lamp-readings.json")


def exact_lower(hits, n):
    """One-sided 95% binomial illustration. Links in the real data are clustered."""
    if not n:
        return None
    if not hits:
        return 0.
    lo, hi = 0., 1.
    for _ in range(60):
        prob = (lo + hi) / 2
        tail = sum(comb(n, i)*prob**i*(1-prob)**(n-i) for i in range(hits, n+1))
        if tail < 0.05:
            lo = prob
        else:
            hi = prob
    return lo


def infer(labels, sources):
    weights = study.reader.load()
    versions = (study.reader.predict_closures, study.reader.predict_document)
    out = []
    for row, raw in zip(labels, sources, strict=True):
        t = raw["text"]
        if (row["id"] != raw["id"] or row["modified"] != raw["modified"]
                or lamp.digest(t) != row["digest"] or field.p.template(t) != row["pattern"]
                or field.p.template(t.split("\n", 1)[1]) != row["body_pattern"]
                or any(n not in t for n in row["expected"])):
            raise ValueError("Check original source selection")
        item = dict(id=row["id"], digest=row["digest"])
        for name, predict in zip(("before", "current"), versions, strict=True):
            result = predict(t, weights)
            item[name] = sorted(set(result["model"]))
            item[name+"_conflicts"] = sorted(set(c["id"] for c in result["conflicts"]))
        out.append(item)
    return out


def measure(rows, name):
    data = [[[x["expected"], None], [y["before"], None], [y["current"], None]] for x, y in rows]
    s = study.statistics(data)["passenger"]
    print(name, len(rows), field.decision(s))
    for mode in ("before", "current"):
        tp, fp, fn = (s[mode+"_"+q] for q in ("correct", "extra", "missed"))
        print(mode, tp, fp, fn, field.ratio(tp, tp+fp), field.ratio(tp, tp+fn),
              "exact sets", sum(x["expected"] == y[mode] for x, y in rows),
              "independence illustration", exact_lower(tp, tp+fp))
    print("Gained", s["gained"], "lost", s["lost"])
    return s


def verify(labels, readings):
    rows = list(zip(labels, readings, strict=True))
    if (len(rows) != 151 or len({r["digest"] for r in labels}) != 151
            or sorted({r["id"] for r in labels}) != [r["id"] for r in labels]
            or sum(bool(r["expected"]) for r in labels) != 86
            or sum(len(r["expected"]) for r in labels) != 124):
        raise ValueError("Label coverage differs")
    for x, y in rows:
        if x["id"] != y["id"] or x["digest"] != y["digest"]:
            raise ValueError("Mismatched first result")
        for ids in [x["expected"], y["before"], y["current"]]:
            if ids != sorted(set(ids)) or not all(isinstance(n, str) for n in ids):
                raise ValueError("Invalid links")
        if x["expected"] != y["current"]:
            print("disagreement", x["id"], x["expected"], y["current"])
        if x["id"] == 1047709:
            print("self-reference", x["id"], "observed", y["current_conflicts"])
    for key, n in (("pattern", 145), ("body_pattern", 138)):
        first = {}
        for x, y in rows:
            first.setdefault(x[key], (x, y))
        if len(first) != n:
            raise ValueError("Masked template counts differ")
        measure(first.values(), key)
    measure(rows, "All locked passages")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path, help="Local output directory from tools/lamp_wording.py")
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    if args.record and not args.captures:
        cli.error("Supply original passages")
    labels = json.loads(LABELS.read_bytes())
    if args.captures:
        observed = infer(labels, json.loads((args.captures / "lamp-wording.json").read_bytes()))
        if args.record:
            with RESULTS.open("x", encoding="utf-8", newline="\n") as out:
                out.write("[\n"+",\n".join(json.dumps(x, separators=(",", ":")) for x in observed)+"\n]\n")
        if observed != json.loads(RESULTS.read_bytes()):
            raise ValueError("First readings changed")
    verify(labels, json.loads(RESULTS.read_bytes()))
