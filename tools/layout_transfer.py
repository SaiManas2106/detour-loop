"""Replay the frozen layout model. Never pool fresh, familiar and development scores."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import group_transfer as prev
from tools import collect_transfer as study
from tools import agency_transfer as test
from tools.train_layout import tables, exercises
import layout_reader as reader

REPORT = study.DATA / "layout-transfer.json"
LOCK = json.loads((study.DATA / "layout-lock.json").read_bytes())
THIRD = json.loads((study.DATA / "group-lock.json").read_bytes())
METHODS = (*prev.METHODS, "layout")
W = reader.load()


def sources():
    rounds = prev.earlier()
    rounds["third"] = prev.sources(THIRD)["new"]
    prior = [row for batch in rounds.values() for row in batch]
    current = study.sources(ROOT / "artifacts/outage14", LOCK, prior)
    fresh = [r for r in current if r["group"] not in LOCK["known_groups"]]
    known = [r for r in current if r["group"] in LOCK["known_groups"]]
    prev.second.check(fresh, prior)
    training = {study.normalized(r["text"]) for r in [*tables(), *exercises(), *prev.schedules()]}
    if any(study.normalized(r["text"]) in training for r in current):
        raise ValueError("Check overlap")
    old_stations = {(r["agency"], r["station"]) for r in prior}
    if any((r["agency"], r["station"]) in old_stations for r in known):
        raise ValueError("Repeated station")
    return dict(new=fresh, familiar=known, **rounds)


def previous():
    retests = json.loads(prev.RETEST.read_bytes())["batches"]
    third = json.loads(prev.REPORT.read_bytes())["batches"]["new"]
    return {name: batch["details"] for name, batch in dict(**retests, third=third).items()}


def identify():
    return dict(weights=test.sha(json.dumps(W, sort_keys=True)), **{
        "baselines": prev.signature(LOCK), "reference": test.sha(json.dumps(THIRD))})


def record(row, old=None):
    if old is None:
        result = prev.record(row, LOCK)
    else:
        if old["sha256"] != test.sha(row["text"]) or row["expected"] != old["expected"]:
            raise ValueError("Changed prior source")
        result = {k: old[k] for k in ("id", "sha256", "agency", "expected", *prev.METHODS)}
    out = reader.predict(row["text"], W)
    for k, (a, b) in out["evidence"].items():
        if study.norm([row["text"][a:b]]) != [k]:
            raise ValueError("Unexpected source span")
    return dict(result, layout=out["model"], layout_scores=out["scores"], evidence=out["evidence"])


def scores(key, rows):
    if key in ("new", "familiar"):
        return test.aggregate(rows, METHODS)
    return test.score(rows, METHODS)


def alternate(rows):
    return test.score([dict(r, expected=study.norm(THIRD["alternative"].get(r["id"], r["expected"])))
                       for r in rows], METHODS)


def build():
    prior = previous()
    batches = {}
    for key, inputs in sources().items():
        if key in prior:
            rows = [record(r, old) for r, old in zip(inputs, prior[key], strict=True)]
        else:
            rows = [record(r) for r in inputs]
        batches[key] = dict(scores=scores(key, rows), details=rows)
    return dict(signature=identify(), batches=batches, route_inclusive=alternate(batches["third"]["details"]))


def validate(data):
    batches, prior = data["batches"], previous()
    if (set(batches) != {"new", "familiar", *prior} or data["signature"] != identify()
            or data["route_inclusive"] != alternate(batches["third"]["details"])):
        raise ValueError("Changed study")
    seen = set()
    for key, batch in batches.items():
        rows = batch["details"]
        if not rows or scores(key, rows) != batch["scores"]:
            raise ValueError("Check recorded results")
        if key in prior:
            for r, old in zip(rows, prior[key], strict=True):
                if any(r[k] != old[k] for k in ("id", "sha256", "agency", "expected", *prev.METHODS)):
                    raise ValueError("Changed baseline")
        for r in rows:
            if r["sha256"] in seen or set(r["evidence"]) != set(r["layout_scores"]):
                raise ValueError("Duplicate or candidate discrepancy")
            seen.add(r["sha256"])
            for name in (METHODS if key not in prior else ("layout",)):
                threshold = test.learner.THRESHOLD if name == "linear" else test.mm.THRESHOLD
                values = r[name + "_scores"]
                if r[name] != sorted(k for k, p in values.items() if p >= threshold):
                    raise ValueError("Check individual scores")
    earlier = {r["agency"] for key in prior for r in batches[key]["details"]}
    if any((r["agency"] in earlier) != (key == "familiar")
           for key in ("new", "familiar") for r in batches[key]["details"]):
        raise ValueError("Publisher overlap")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--inputs", action="store_true")
    args = parser.parse_args()
    if args.record:
        data = build()
        validate(data)
        with REPORT.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(data, out, indent=2)
            out.write("\n")
    data = json.loads(REPORT.read_bytes())
    validate(data)
    if args.inputs and data != build():
        raise ValueError("Check private replay")
    for name in ("earlier", "first", "second", "third", "familiar", "new"):
        batch = data["batches"][name]
        if name in ("new", "familiar"):
            print(name)
            test.show(batch)
        else:
            m = batch["scores"]["methods"]["layout"]
            print("Retest", name, m["tp"], m["fp"], m["fn"])
