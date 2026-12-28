"""Frozen standalone model comparison. Only explicit capture runs use local inference."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from language import RX, references
import focused_reader as old
import outage_reader as role
import lift_classifier as learner
import local_reader as local
from tools.local_study import summarize, sha

DATA = ROOT / "data"
INPUT = ROOT / "artifacts/outage10"
SOURCES = {
    "us": "5f9edf89fca0c67fd6768c7097c84e285c9971cfaca75ca00c05267ad50f6984",
    "euro": "628f0d8aef908aad4fcaf055d2bf1c75f0868ae1ebe49b3f07ec0934e32c3120",
    "asia": "ecc8fc95eaeed4415886811bdbc8b74e5e66783a6217270e511828dfdf84bd70",
    "campus": "e57a6961162e22a58a69fa8ee416bc1f83ee0e2dca789d8e2aa5f6aefa5c6778",
    "conditional": "8d478353a2d300b36b76bed64253106c58dca1e0eb4b0dc817bacc0359a0bb6a",
    "adjacent": "5d2b8ac3ba6f14cb871fe59f1b509ce43512d76a0f4fa460d83c6b84ff92ee2b",
}
FAMILIAR = {"Transport for NSW", "Transperth"}
METHODS = ("baseline", "model", "trained", "desk")
WEIGHTS = json.loads(learner.WEIGHTS.read_bytes())["weights"]


def normalized(text):
    return re.sub(r"\W", "", text.casefold())


def earlier():
    """Private overlap check across the teaching data and retained prior studies."""
    from tools import cross_agency, operator_check, canada, grounded_study, direction_study, route_study
    docs = [r["text"] for r in learner.training_rows()]
    docs.extend(r[3] for name in cross_agency.LOCKS for r in cross_agency.inputs(name))
    docs.extend(r["text"] for name in operator_check.LOCKS for r in operator_check.source(name))
    docs.extend(r["text"] for r in canada.sources())
    docs.extend(r["text"] for name in (*grounded_study.SOURCES, *grounded_study.FRESH)
                for r in grounded_study.samples(name))
    docs.extend(direction_study.records()[0].values())
    docs.extend(r["text"] for name in (*route_study.LOCKS, *route_study.NEW)
                for r in route_study.source(name))
    docs.extend(s for x, _ in role.EXAMPLES for s in ([x] if isinstance(x, str) else x))
    docs.extend(x for x, _ in old.EXAMPLES)
    return {normalized(t) for t in docs}


def source(group, digest=None):
    folder = INPUT / group
    raw = (folder / "rows.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != (digest or SOURCES[group]):
        raise ValueError(f"{group} has changed")
    rows = json.loads(raw)
    blind = json.loads((folder / "blind.json").read_bytes())
    second = json.loads((folder / "second.json").read_bytes())
    if (len(second) != len(rows) or len({r["id"] for r in second}) != len(rows)
            or [{k: r[k] for k in ("id", "agency", "station", "url", "text")} for r in rows] != blind):
        raise ValueError("Check blind projection")
    labels = {r["id"]: sorted(r["expected"]) for r in second}
    for r in rows:
        # The primary criterion requires a recommendation. Reporting the
        # floors a working lift serves is ambiguous, so retain both readings.
        if r["id"] == "campus10-013" and r["expected"] == ["1"] and labels[r["id"]] == []:
            r["expected"] = []
        if sorted(r["expected"]) != labels[r["id"]]:
            raise ValueError(f"Resolve label disagreement for {r['id']} before inference")
    return rows


def sources(groups):
    known = earlier()
    out = {}
    for g in groups:
        rows = source(g, groups[g])
        for row in rows:
            key = normalized(row["text"])
            if not key or key in known:
                raise ValueError("Overlapping source " + row["id"])
            known.add(key)
        out[g] = rows
    return out


def cohort(group, agency):
    if group in ("asia", "us", "euro"):
        return "familiar" if agency in FAMILIAR else "transport"
    return group


def thread_hash():
    spec = [old.messages(""), old.SCHEMA, role.messages([]), role.SCHEMA]
    return sha(json.dumps(spec, sort_keys=True))


def ask(text):
    started = time.monotonic()
    prior = {}
    # Use the old prompt on its original input. Never call the desk to
    # arbitrate a response. An oversized prior input is a failed example.
    oversized = len(text) > 3000
    if not oversized:
        for code in old.inventory(text):
            try:
                prior[code] = old.classify(old.highlight(text, code))
            except local.LocalError:
                prior[code] = "FAILED"
    spent = round((time.monotonic() - started) * 1000)
    result = role.infer(text)
    return dict(prior=prior, votes=result["votes"], times_ms=[spent, result["ms"]],
                oversized=oversized)


def positives(votes):
    return sorted(k for k, v in votes.items() if v == "USE")


def record(group, row, answers):
    text = row["text"]
    fit = learner.predict(text, WEIGHTS)
    if (set(answers["votes"]) != set(fit["scores"]) or answers["oversized"] != (len(text) > 3000)
            or set(answers["prior"]) != (set() if answers["oversized"] else set(fit["scores"]))):
        raise ValueError("Inconsistent candidate inventory")
    # Collapse digit-only template variations. A separate input comparison
    # uses the exact text of every marked question to expose repetitions.
    template = sha(re.sub(r"\d+", "#", " ".join(text.lower().split())))
    return dict(id=row["id"], agency=row["agency"], station=row["station"], url=row["url"],
                cohort=cohort(group, row["agency"]), sha256=sha(text), normalized=sha(normalized(text)),
                template=template, expected=sorted(row["expected"]), baseline=positives(answers["prior"]),
                model=positives(answers["votes"]), failure="FAILED" in answers["votes"].values(),
                baseline_failure=answers["oversized"] or "FAILED" in answers["prior"].values(),
                trained=fit["model"], scores=fit["scores"], evidence=fit["evidence"],
                desk=sorted({r["to"] for r in references(text)}), **answers)


def breakdown(rows):
    result = summarize(rows, METHODS)
    result["prior_failures"] = sum(r["baseline_failure"] for r in rows)
    result["no_candidates"] = sum(not r["votes"] for r in rows)
    result["questions"] = sum(len(r["votes"]) for r in rows)
    result["prior_questions"] = sum(len(r["prior"]) for r in rows)
    result["missed_candidates"] = sum(len(set(r["expected"]) - r["votes"].keys()) for r in rows)
    return result


def aggregate(rows):
    by_group = defaultdict(list)
    for r in rows:
        by_group[r["cohort"]].append(r)
    result = {}
    for g, items in by_group.items():
        one = {}
        for r in items:
            one.setdefault(r["template"], r)
        result[g] = dict(all=breakdown(items), one_per_template=breakdown(list(one.values())))
        if any(r["id"] == "campus10-013" for r in items):
            result[g]["alternate"] = breakdown([
                dict(r, expected=["1"]) if r["id"] == "campus10-013" else r for r in items])
    return result


def verify(report, groups, originals=None):
    rows = report["details"]
    if (report["inputs"] != {g: SOURCES[g] for g in groups} or report["runtime"]["digest"] != local.DIGEST
            or report["runtime"]["options"] != local.OPTIONS or report["prompts"] != thread_hash()
            or report["weights"] != sha(json.dumps(WEIGHTS, sort_keys=True))
            or len({r["normalized"] for r in rows}) != len(rows) or not rows
            or len({r["id"] for r in rows}) != len(rows) or aggregate(rows) != report["scores"]):
        raise ValueError("Check model, inputs and reported results")
    for r in rows:
        url = urlsplit(r["url"])
        if (url.scheme != "https" or url.username or set(r["votes"]) != set(r["scores"])
                or set(r["evidence"]) != set(r["scores"])
                or set(r["prior"]) != (set() if r["oversized"] else set(r["votes"]))
                or set(r["votes"].values()) - {"USE", "OTHER", "DOWN", "FAILED"}
                or set(r["prior"].values()) - {"USE", "OTHER", "FAILED"}
                or r["model"] != positives(r["votes"]) or r["baseline"] != positives(r["prior"])
                or r["trained"] != sorted(k for k, v in r["scores"].items() if v >= learner.THRESHOLD)
                or r["failure"] != ("FAILED" in r["votes"].values())
                or r["baseline_failure"] != (r["oversized"] or "FAILED" in r["prior"].values())):
            raise ValueError("Changed verdict")
    if originals:
        merged = [(g, r) for g in groups for r in originals[g]]
        for (g, original), r in zip(merged, rows, strict=True):
            answers = {k: r[k] for k in ("prior", "votes", "times_ms", "oversized")}
            if record(g, original, answers) != r:
                raise ValueError("Changed source or prediction")


def capture(path, originals):
    if path.exists():
        raise ValueError("Never overwrite the first run")
    runtime = local.identity()
    runtime.pop("prompt_sha256")
    rows = []
    journal = path.with_suffix(".jsonl")
    previous = {}
    if journal.exists():
        for line in journal.read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            if item["runtime"] != runtime or item["prompts"] != thread_hash() or item["sha"] in previous:
                raise ValueError("Invalid partial run")
            previous[item["sha"]] = item["answers"]
    with journal.open("a", encoding="utf-8", newline="\n") as out:
        for group, items in originals.items():
            for item in items:
                digest = sha(item["text"])
                if digest not in previous:
                    previous[digest] = ask(item["text"])
                    out.write(json.dumps(dict(sha=digest, runtime=runtime, prompts=thread_hash(),
                                              answers=previous[digest])) + "\n")
                    out.flush()
                rows.append(record(group, item, previous[digest]))
            print("Captured", group, len(items), flush=True)
    report = dict(inputs={g: SOURCES[g] for g in originals}, runtime=runtime, prompts=thread_hash(),
                  weights=sha(json.dumps(WEIGHTS, sort_keys=True)), scores=aggregate(rows), details=rows)
    verify(report, originals.keys(), originals)
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2)
        f.write("\n")


def show(report):
    for group, scores in report["scores"].items():
        totals = scores["all"]
        print(group, totals["cases"], "notices,", totals["questions"], "questions")
        for key, s in totals["metrics"].items():
            print(key, s["tp"], "correct", s["fp"], "extra", s["fn"], "missed", s["lost"])
    print("Verified", len(report["details"]), "actual or conditional outage passages")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true")
    parser.add_argument("--inputs", action="store_true")
    args = parser.parse_args()
    originals = sources(SOURCES) if args.capture or args.inputs else None
    path = (INPUT if args.capture else DATA) / "outage-first.json"
    if args.capture:
        capture(path, originals)
    report = json.loads(path.read_bytes())
    verify(report, SOURCES, originals)
    show(report)
