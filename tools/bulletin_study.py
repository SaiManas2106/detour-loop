"""Replay a field-aware reader, separating earlier cases from new transport sources."""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import transit_study as first
from tools.train_bulletin import examples
import bulletin_reader as model

DATA = first.study.DATA
LOCK = json.loads((DATA / "bulletin-lock.json").read_bytes())
REPORT = DATA / "bulletin-results.json"
W = model.load()
METHODS = ("transit", "bulletin")


def signature():
    return dict(model=first.digest(W), baseline=first.signature(), lock=first.digest(LOCK))


def sources():
    prior, known = first.sources()
    fresh = first.study.sources(ROOT / "artifacts/outage16", LOCK, prior + known)
    first.prior.prev.second.check(fresh, prior + known)
    training = {first.study.normalized(t) for t, _ in [*examples(), *first.examples()]}
    if any(first.study.normalized(r["text"]) in training for r in fresh):
        raise ValueError("Check overlap")
    return prior, known, fresh


def add_result(r, text):
    z = model.predict(text, W)
    first.check_spans(text, z)
    for conflict in z["conflicts"]:
        for a, b in conflict["affected_spans"]:
            if first.study.norm([text[a:b]]) != [conflict["id"]]:
                raise ValueError("Conflicting span does not match the printed ID")
    return dict(r, bulletin=z["model"], bulletin_scores=z["scores"], bulletin_spans=z["evidence"],
                conflicts=z["conflicts"])


def alternative_hash(text):
    field = re.search(r"(?im)^solution de report\s*:\s*([^\n]+)", text)
    advice = field[1] if field else text
    return first.study.sha(re.sub(r"\d+", "#", " ".join(advice.casefold().split())))


def breakdown(known, fresh):
    old_lifts = [r for r in known if r["kind"] == "elevator" and not r["development"]]
    lifts = [r for r in fresh if r["kind"] == "elevator"]
    municipal = [r for r in lifts if r["id"] in LOCK["municipal"]]
    operators = [r for r in lifts if r["id"] not in LOCK["municipal"]]
    one = first.first_per(old_lifts, lambda r: (r["kind"], r["advice_pattern"]))
    return dict(first=first.aggregate(fresh, METHODS), operators=first.score(operators, METHODS),
                municipal=first.score(municipal, METHODS), retest=first.aggregate(known, METHODS),
                one_per_advice=first.score(one, METHODS),
                conflict_ids=sorted(r["id"] for r in known + fresh if r["conflicts"]))


def build():
    prior, known, fresh = sources()
    old = json.loads(first.REPORT.read_bytes())
    original = {r["id"]: r for r in old["details"]}
    retest = []
    for r in known:
        row = dict(original[r["id"]], advice_pattern=alternative_hash(r["text"]))
        retest.append(add_result(row, r["text"]))
    new = [add_result(first.record(r, LOCK), r["text"]) for r in fresh]
    regression = {r["id"]: model.predict(r["text"], W)["model"] for r in prior}
    return dict(signature=signature(), scores=breakdown(retest, new), regression=regression,
                retest=retest, fresh=new)


def validate(data):
    old = json.loads(first.REPORT.read_bytes())
    if (signature() != data["signature"] or old["regression"]["predictions"] != data["regression"]
            or data["scores"] != breakdown(data["retest"], data["fresh"])):
        raise ValueError("Check field results or prior regressions")
    for a, b in zip(old["details"], data["retest"], strict=True):
        if any(b[k] != v for k, v in a.items()):
            raise ValueError("Replaced previous first reading")
    seen = set()
    for r in data["fresh"] + data["retest"]:
        if (r["sha256"] in seen or set(r["bulletin_spans"]) != set(r["bulletin_scores"])
                or not r["url"].startswith("https://")):
            raise ValueError("Check source")
        seen.add(r["sha256"])
        for method in METHODS:
            if r[method] != sorted(k for k, v in r[method + "_scores"].items() if v >= model.THRESHOLD):
                raise ValueError("Check model decision")
        for conflict in r["conflicts"]:
            key = conflict["id"]
            if (key not in r["bulletin"] or r["bulletin_spans"][key] != conflict["recommendation_span"]
                    or not conflict["affected_spans"] or conflict["recommendation_span"] in conflict["affected_spans"]):
                raise ValueError("Check conflicting evidence")
    if set(LOCK["municipal"]) - {r["id"] for r in data["fresh"]}:
        raise ValueError("Missing municipal case")


if __name__ == "__main__":
    import argparse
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
        raise ValueError("Changed original or inference")
    s = data["scores"]
    for key, batch in (("Retest", s["retest"]["elevator"]), ("Per advice", s["one_per_advice"]),
                       ("New operators", s["operators"]), ("City", s["municipal"]),
                       ("Other interruptions", s["first"]["other"])):
        m = batch["methods"]["bulletin"]
        print(key, batch["cases"], "TP/FP/FN", m["tp"], m["fp"], m["fn"])
