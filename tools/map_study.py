"""Verify final station cases and report the entire sequence without pooling retests."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import bulletin_study as previous
from tools.train_map import examples
import map_reader as reader

first = previous.first
DATA = previous.DATA
LOCK = json.loads((DATA / "map-lock.json").read_bytes())
REPORT = DATA / "map-results.json"
W = reader.load()
METHODS = ("bulletin", "map")


def sources():
    prior, known, additional = previous.sources()
    past = prior + known + additional
    fresh = first.study.sources(ROOT / "artifacts/outage17", LOCK, past)
    first.prior.prev.second.check(fresh, past)
    training = {first.study.normalized(t) for t, _ in [*examples(), *previous.examples(), *first.examples()]}
    if any(first.study.normalized(r["text"]) in training for r in fresh):
        raise ValueError("Check exposure")
    return prior, known + additional, fresh


def signature():
    return dict(model=first.digest(W), baseline=previous.signature(), lock=first.digest(LOCK))


def prospective():
    # Keep one reading per case at the version tested immediately after its
    # collection. No later model result enters this history.
    rounds = json.loads(previous.REPORT.read_bytes())
    return [(r, "transit") for r in rounds["retest"] if not r["development"]] + [
        (r, "bulletin") for r in rounds["fresh"]]


def sequence(fresh):
    track = prospective() + [(r, "map") for r in fresh]
    if len({r["sha256"] for r, _ in track}) != len(track):
        raise ValueError("Repeated first result")
    samples = [dict(r, first_reading=r[key]) for r, key in track]
    lifts = [r for r in samples if r["kind"] == "elevator"]
    municipal = set(LOCK["municipal"] + previous.LOCK["municipal"])
    operators = [r for r in lifts if r["id"] not in municipal]
    groups = dict(all=samples, elevator=lifts, operators=operators,
                  without_self_reference=[r for r in operators if not r["self_reference"]],
                  other=[r for r in samples if r["kind"] != "elevator"])
    return {k: first.score(v, ("first_reading",)) for k, v in groups.items()}


def summaries(fresh, retest, past):
    municipal = [r for r in fresh if r["id"] in LOCK["municipal"]]
    operators = [r for r in fresh if r["id"] not in LOCK["municipal"]]
    return dict(earlier=first.score(past, METHODS), retest=first.score(retest, METHODS),
                fresh_operators=first.score(operators, METHODS), fresh_municipal=first.score(municipal, METHODS),
                fresh_all=first.score(fresh, METHODS))


def read_row(r, base):
    text = r["text"]
    if first.study.sha(text) != base["sha256"] or r["expected"] != base["expected"]:
        raise ValueError("Changed source")
    result = reader.predict(text, W)
    first.check_spans(text, result)
    return dict(id=r["id"], agency=r["agency"], station=r["station"], url=r["url"],
                expected=r["expected"], sha256=base["sha256"], kind=base["kind"],
                self_reference=base["self_reference"], bulletin=base["bulletin"],
                bulletin_scores=base["bulletin_scores"], map=result["model"], map_scores=result["scores"],
                evidence=result["evidence"], conflicts=result["conflicts"],
                mentions=[[list(x) for x in m.codes] for m in reader.contextualize(text)])


def earlier_rows(answers):
    original = first.historical()
    # The published transit study records the 194 initial predictions.
    # Bulletin verification previously checked that no prediction changed.
    preds = json.loads(previous.REPORT.read_bytes())["regression"]
    if answers.keys() != original.keys() or preds.keys() != original.keys():
        raise ValueError("Incomplete regression history")
    return [dict(id=k, expected=r["expected"], agency=r["agency"], bulletin=preds[k], map=answers[k])
            for k, r in original.items()]


def build():
    past, seen, original = sources()
    prior = json.loads(previous.REPORT.read_bytes())
    lookup = {r["id"]: r for r in prior["retest"] + prior["fresh"]}
    answers = {r["id"]: reader.predict(r["text"], W)["model"] for r in past}
    retest = [read_row(r, lookup[r["id"]]) for r in seen]
    fresh = [read_row(r, previous.add_result(first.record(r, LOCK), r["text"])) for r in original]
    return dict(signature=signature(), scores=summaries(fresh, retest, earlier_rows(answers)),
                first_readings=sequence(fresh), fresh=fresh, retest=retest, regression=answers)


def validate(data):
    fresh, retest = data["fresh"], data["retest"]
    if (signature() != data["signature"] or sequence(fresh) != data["first_readings"]
            or data["scores"] != summaries(fresh, retest, earlier_rows(data["regression"]))):
        raise ValueError("Changed map results")
    prior = json.loads(previous.REPORT.read_bytes())
    lookup = {r["id"]: r for r in prior["retest"] + prior["fresh"]}
    if ({r["id"] for r in retest} != lookup.keys()
            or {r["agency"] for r in retest} & {r["agency"] for r in fresh}):
        raise ValueError("Check operator or notice overlap")
    for r in retest + fresh:
        if r["id"] in lookup and any(r[k] != lookup[r["id"]][k] for k in (
                "expected", "sha256", "agency", "station", "url", "bulletin", "bulletin_scores", "kind")):
            raise ValueError("Changed prior case")
        if not r["url"].startswith("https://"):
            raise ValueError("Missing source")
        for method in METHODS:
            if r[method] != sorted(k for k, v in r[method + "_scores"].items() if v >= reader.THRESHOLD):
                raise ValueError("Changed decision")
        spans = {(k, a, b) for m in r["mentions"] for k, a, b in m if 0 <= a < b}
        if ({k for k, a, b in spans} != r["map_scores"].keys() or r["evidence"].keys() != r["map_scores"].keys()
                or any((k, a, b) not in spans for k, (a, b) in r["evidence"].items())):
            raise ValueError("Missing source evidence")
        for conflict in r["conflicts"]:
            k = conflict["id"]
            if (k not in r["map"] or conflict["recommendation_span"] != r["evidence"][k]
                    or any((k, a, b) not in spans for a, b in conflict["affected_spans"])):
                raise ValueError("Missing conflict evidence")


if __name__ == "__main__":
    first.run(REPORT, build, validate)
