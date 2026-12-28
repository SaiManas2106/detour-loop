"""Replay the group-aware classifier. Earlier sources are regressions only."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import agency_transfer as test
from tools import collect_transfer as study
from tools import structured_transfer as second
from tools.train_groups import schedules
from tools.outage_study import sha
import group_reader as group

RETEST = study.DATA / "group-retest.json"
REPORT = study.DATA / "group-transfer.json"
W = group.load()
METHODS = (*test.LINEAR, "groups")


def earlier():
    first = study.sources()
    next_set = second.sources()
    prior = [dict(r, group="prior", expected=study.norm(r["expected"]))
             for batch in study.old.originals().values() for r in batch]
    return dict(earlier=prior, first=first, second=next_set)


def sources(lock):
    prior = [r for batch in earlier().values() for r in batch]
    inputs = study.sources(ROOT / "artifacts/outage13", lock, prior)
    second.check(inputs, prior)
    examples = {study.normalized(r["text"]) for r in schedules()}
    if any(study.normalized(r["text"]) in examples for r in inputs):
        raise ValueError("Check teaching overlap")
    return dict(new=inputs)


def record(row, lock):
    old = test.record(row, lock)
    text = row["text"]
    answer = group.predict(text, W)
    old.update(groups=answer["model"], groups_scores=answer["scores"], group_spans=answer["evidence"])
    for key, (a, b) in answer["evidence"].items():
        if study.canonical(text[a:b]) != key:
            raise ValueError("Lost source position")
    return old


def signature(lock):
    return dict(lock=sha(json.dumps(lock)), old=test.model_hashes(), weights=sha(json.dumps(W, sort_keys=True)))


def sensitivity(rows, lock):
    return test.aggregate([dict(r, expected=study.norm(lock["alternative"].get(r["id"], r["expected"])))
                           for r in rows], METHODS)["groups"]["all"]["full"]


def build(lock, batches):
    out = dict(signature=signature(lock), batches={})
    for key, batch in batches.items():
        rows = [record(r, lock) for r in batch]
        scores = test.aggregate(rows, METHODS) if key == "new" else test.score(rows, METHODS)
        out["batches"][key] = dict(scores=scores, details=rows)
        if key == "new":
            out["route_inclusive"] = sensitivity(rows, lock)
    return out


def verify(data, lock, retest, inputs=None):
    if data["signature"] != signature(lock) or set(data["batches"]) != (
            {"earlier", "first", "second"} if retest else {"new"}):
        raise ValueError("Check version")
    prior = {}
    for filename in ("outage-followup.json", "agency-transfer.json", "structured-transfer.json"):
        original = json.loads((study.DATA / filename).read_bytes())
        prior.update({r["sha256"]: r for r in original["details"]})
    seen = set()
    for key, batch in data["batches"].items():
        rows = batch["details"]
        scores = test.score(rows, METHODS) if retest else test.aggregate(rows, METHODS)
        if not retest and data["route_inclusive"] != sensitivity(rows, lock):
            raise ValueError("Check second route reading")
        if batch["scores"] != scores or not rows:
            raise ValueError("Check summary")
        for r in rows:
            if (r["sha256"] in seen or (r["sha256"] in prior) != retest
                    or not r["url"].startswith("https://") or set(r["group_spans"]) != set(r["groups_scores"])):
                raise ValueError("Check source")
            seen.add(r["sha256"])
            if retest:
                old = prior[r["sha256"]]
                if (any(old[k] != r[k] for k in ("id", "expected", "agency", "url"))
                        or old.get("trained", old.get("linear")) != r["linear"]
                        or any(old[k] != r[k] for k in test.LINEAR if k in old)):
                    raise ValueError("Changed prior case")
            for method in METHODS:
                threshold = test.learner.THRESHOLD if method == "linear" else test.mm.THRESHOLD
                values = r[method + "_scores"]
                if r[method] != sorted(k for k, v in values.items() if v >= threshold):
                    raise ValueError("Check probabilities")
    if retest and seen != prior.keys():
        raise ValueError("Incomplete regression set")
    if inputs and build(lock, inputs) != data:
        raise ValueError("Changed source or prediction")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--inputs", action="store_true")
    parser.add_argument("--retest", action="store_true")
    args = parser.parse_args()
    if args.retest:
        lock = dict(scope={**study.LOCK["scope"], **second.LOCK["scope"]},
                    facilities=second.LOCK["facilities"])
        report_path = RETEST
    else:
        lock = json.loads((study.DATA / "group-lock.json").read_bytes())
        report_path = REPORT
    batches = None
    if args.record or args.inputs:
        batches = earlier() if args.retest else sources(lock)
    if args.record:
        data = build(lock, batches)
        verify(data, lock, args.retest)
        with report_path.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(data, out, indent=2)
            out.write("\n")
    data = json.loads(report_path.read_bytes())
    verify(data, lock, args.retest, batches)
    for name, batch in data["batches"].items():
        if not args.retest:
            test.show(batch)
        else:
            m = batch["scores"]["methods"]["groups"]
            print("Known", name, batch["scores"]["cases"], "cases, TP/FP/FN", m["tp"], m["fp"], m["fn"])
