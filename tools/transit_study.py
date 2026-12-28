"""Verify the first transit-only comparison. Text stays in ignored captures."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import collect_transfer as study
from tools import layout_transfer as prior
from tools.agency_eval import interval
from tools.language_eval import metrics
from tools.train_transit import examples
import transit_reader as reader

REPORT = study.DATA / "transit-results.json"
LOCK = json.loads((study.DATA / "transit-lock.json").read_bytes())
W = reader.load()
METHODS = ("layout", "transit")


def digest(value):
    return study.sha(json.dumps(value, sort_keys=True))


def signature():
    return dict(lock=digest(LOCK), weights=digest(W), layout=digest(prior.W))


def sources():
    past = [row for batch in prior.sources().values() for row in batch]
    current = study.sources(ROOT / "artifacts/outage15", LOCK, past)
    prior.prev.second.check(current, past)
    training = {study.normalized(t) for t, _ in examples()}
    training.update(study.normalized(r["text"]) for r in (
        *prior.exercises(), *prior.tables(), *prior.prev.schedules()))
    for r in current:
        if study.normalized(r["text"]) in training:
            raise ValueError("Check prior exposure")
    return past, current


def score(rows, methods=METHODS):
    result = {}
    base = methods[0]
    for key in methods:
        m = metrics(rows, key)
        for rate, error in (("precision", "fp"), ("recall", "fn")):
            m[rate + "_interval"] = interval(m["tp"], m["tp"] + m[error])
        if key != base:
            lost = {r["id"]: sorted((set(r[base]) & set(r["expected"])) - set(r[key])) for r in rows}
            m["lost"] = {k: v for k, v in lost.items() if v}
            m["passes"] = (m["tp"] > 0 and not m["lost"] and m["tp"] >= result[base]["tp"]
                           and 100*m["tp"] >= 95*(m["tp"] + m["fp"]))
        result[key] = m
    return dict(cases=len(rows), positive_cases=sum(bool(r["expected"]) for r in rows),
                publishers=len({r["agency"] for r in rows}),
                positive_publishers=len({r["agency"] for r in rows if r["expected"]}), methods=result)


def first_per(rows, key):
    unique = {}
    for r in rows:
        unique.setdefault(key(r), r)
    return list(unique.values())


def aggregate(rows, methods=METHODS):
    fresh = [r for r in rows if not r["development"]]
    lifts = [r for r in fresh if r["kind"] == "elevator"]
    groups = dict(all_fresh=fresh, elevator=lifts,
                  other=[r for r in fresh if r["kind"] != "elevator"],
                  without_challenges=[r for r in lifts if not r["self_reference"]],
                  one_per_pattern=first_per(lifts, lambda r: r["template"]),
                  one_per_asset=first_per(lifts, lambda r: (r["agency"], r["asset"] or r["id"])),
                  directly_opened=[r for r in lifts if not r["indexed"]],
                  development=[r for r in rows if r["development"]])
    for key in ("agency", "language"):
        for value in sorted({r[key] for r in lifts}):
            groups[key + "/" + value] = [r for r in lifts if r[key] == value]
    return {k: score(items, methods) for k, items in groups.items() if items}


def metadata(r, lock):
    key = r["id"]
    return dict(development=r["group"] in lock["development"],
                language=lock["language"][r["group"]], kind=lock["other"].get(key, "elevator"),
                asset=lock["assets"].get(key), self_reference=key in lock["self_references"],
                indexed=key in lock["indexed"])


def record(row, lock):
    text = row["text"]
    r = {k: row[k] for k in ("id", "agency", "station", "url", "expected", "group")}
    # Keep one sensitivity case per digit-normalized notice after masking
    # the station heading. Templates that vary in destinations may survive.
    plain = " ".join(text.lower().replace(row["station"].lower(), "@").split())
    template = study.sha(re.sub(r"\d+", "#", plain))
    r.update(sha256=study.sha(text), template=template, **metadata(r, lock))
    for method, module, w in (("layout", prior.reader, prior.W), ("transit", reader, W)):
        result = module.predict(text, w)
        r[method], r[method + "_scores"] = result["model"], result["scores"]
        if method == "transit":
            r["evidence"] = result["evidence"]
            check_spans(text, result)
    return r


def check_spans(text, result):
    for k, (a, b) in result["evidence"].items():
        if study.norm([text[a:b]]) != [k]:
            raise ValueError("Source offsets do not reproduce the ID")


def historical():
    return {r["id"]: r for b in json.loads(prior.REPORT.read_bytes())["batches"].values() for r in b["details"]}


def build():
    past, fresh = sources()
    known = historical()
    old = []
    for row in past:
        r = known[row["id"]]
        if r["sha256"] != study.sha(row["text"]) or row["expected"] != r["expected"]:
            raise ValueError("Check past inputs")
        result = reader.predict(row["text"], W)
        check_spans(row["text"], result)
        old.append(dict(id=r["id"], agency=r["agency"], expected=r["expected"], layout=r["layout"],
                        transit=result["model"]))
    rows = [record(row, LOCK) for row in fresh]
    return dict(signature=signature(), scores=aggregate(rows), details=rows,
                regression=dict(scores=score(old), predictions={r["id"]: r["transit"] for r in old}))


def validate(data):
    rows = data["details"]
    if (signature() != data["signature"] or data["scores"] != aggregate(rows)
            or len({r["id"] for r in rows}) != len(rows) or len({r["sha256"] for r in rows}) != len(rows)):
        raise ValueError("Check transfer set")
    known = historical()
    old = [dict(r, transit=data["regression"]["predictions"][key]) for key, r in known.items()]
    if data["regression"]["scores"] != score(old):
        raise ValueError("Changed prior results")
    if {r["agency"] for r in old} & {r["agency"] for r in rows}:
        raise ValueError("Check agency overlap")
    for r in rows:
        if (urlsplit(r["url"]).scheme != "https" or not urlsplit(r["url"]).hostname
                or any(r[k] != v for k, v in metadata(r, LOCK).items())
                or set(r["evidence"]) != set(r["transit_scores"])):
            raise ValueError("Check source")
        for method in METHODS:
            if r[method] != sorted(k for k, v in r[method + "_scores"].items() if v >= reader.THRESHOLD):
                raise ValueError("Changed decision")


def run(path, create, check):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--inputs", action="store_true")
    args = parser.parse_args()
    if args.record:
        data = create()
        check(data)
        with path.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(data, out, indent=2)
            out.write("\n")
    data = json.loads(path.read_bytes())
    check(data)
    if args.inputs and data != create():
        raise ValueError("Input replay differs")
    for key, s in data["scores"].items():
        if "/" not in key:
            print(key, s["cases"], "TP/FP/FN", " ".join(
                f"{k} {v['tp']}/{v['fp']}/{v['fn']}" for k, v in s["methods"].items()))


if __name__ == "__main__":
    run(REPORT, build, validate)
