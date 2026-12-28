"""Score immutable first readings separately from subsequent development retests."""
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
from tools.language_eval import metrics
from tools.agency_eval import interval
from tools.outage_study import WEIGHTS, learner, sha, positives
from tools.collect_transfer import local, DATA, FOLDER, LOCK, ml, mm, EXPANDED
from outage_mentions import mentions
import structured_reader as sr

REPORT = DATA / "agency-transfer.json"
LINEAR = ("linear", "mention_linear", "structured")
LLAMA = ("llama", "mention_llama")
W = mm.load()
S = sr.load()


def score(rows, methods):
    out = {}
    for key in methods:
        m = metrics(rows, key)
        for rate, error in (("precision", "fp"), ("recall", "fn")):
            m[rate + "_interval"] = interval(m["tp"], m["tp"] + m[error])
        if key in LLAMA:
            m["failures"] = sum("FAILED" in (r["votes"] if key == "mention_llama"
                                            else r["prior"].values()) for r in rows)
        baselines = {"layout": (*LINEAR, "groups"), "groups": LINEAR,
                     "structured": LINEAR[:2], "mention_linear": ("linear",),
                     "mention_llama": ("llama",)}.get(key)
        if baselines:
            lost = {}
            for ref in methods:
                if ref == key:
                    continue
                changes = {r["id"]: sorted((set(r[ref]) & set(r["expected"])) - set(r[key])) for r in rows}
                lost[ref] = {k: v for k, v in changes.items() if v}
            m["lost_vs"] = lost
            m["passes_on_sample"] = (m["tp"] > 0 and 100*m["tp"] >= 95*(m["tp"]+m["fp"])
                                     and not any(lost[k] for k in baselines)
                                     and not m.get("failures", 0))
        out[key] = m
    return dict(cases=len(rows), positives=sum(bool(r["expected"]) for r in rows),
                publishers=len(set(r["agency"] for r in rows)), methods=out)


def aggregate(rows, methods):
    groups = defaultdict(list)
    by_agency = defaultdict(list)
    for r in rows:
        groups["all"].append(r)
        groups[r["cohort"]].append(r)
        if r["cohort"] in ("transport", "facilities"):
            groups["elevator_outages"].append(r)
        by_agency[r["agency"]].append(r)
    results = {}
    for g, items in groups.items():
        one = {}
        for r in items:
            one.setdefault(r["template"], r)
        results[g] = dict(full=score(items, methods), first_per_pattern=score(list(one.values()), methods))
    return dict(groups=results, agencies={k: score(v, methods) for k, v in by_agency.items()})


def record(row, lock, votes=None):
    text = row["text"]
    prior = learner.predict(text, WEIGHTS, EXPANDED)
    middle = mm.predict(text, W)
    current = sr.predict(text, S)
    spans = sorted(set((i, j) for m in sr.contextualize(text) for _, i, j in m.codes))
    template = text
    for i, j in reversed(spans):
        template = template[:i] + "#" + template[j:]
    template = sha(re.sub(r"\d+", "#", " ".join(template.casefold().split())))
    group = "transport" if row["group"] == "transport" or row["id"] in lock.get("transport", []) else "facilities"
    if row["id"] in lock.get("facilities", []):
        group = "facilities"
    if row["id"] in lock["scope"]:
        group = "other_interruption"
    result = dict(id=row["id"], agency=row["agency"], station=row["station"], url=row["url"],
                  cohort=group, sha256=sha(text), expected=row["expected"], template=template)
    for name, output in zip(LINEAR, (prior, middle, current), strict=True):
        result[name] = output["model"]
        result[name + "_scores"] = output["scores"]
    result["source_spans"] = current["evidence"]
    if votes is not None:
        if set(prior["scores"]) != set(votes["prior"]):
            raise ValueError("Check prior candidates")
        result.update(prior=votes["prior"], votes=votes["votes"], llama=positives(votes["prior"]),
                      questions=[sha(ml.question(m)) for m in mentions(text)],
                      groups=[[code for code, _, _ in m.codes] for m in mentions(text)])
        result["mention_llama"] = accepted(result)
    return result


def accepted(row):
    return sorted({code for group, vote in zip(row["groups"], row["votes"], strict=True)
                   if vote == "USE" for code in group})


def model_hashes():
    return [sha(json.dumps(w, sort_keys=True)) for w in (WEIGHTS, W, S)]


def validate(data, lock, inputs=None):
    rows = data["details"]
    methods = LINEAR
    if "runtime" in data:
        methods += LLAMA
        if (data["runtime"]["digest"] != local.DIGEST or data["runtime"]["options"] != local.OPTIONS
                or data["prompts"] != study.identify()):
            raise ValueError("Changed model or prompt")
    if (data["lock"] != sha(json.dumps(lock)) or data["weights"] != model_hashes()
            or data["scores"] != aggregate(rows, methods) or not rows
            or len(set(r["sha256"] for r in rows)) != len(rows)
            or len(set(r["id"] for r in rows)) != len(rows)):
        raise ValueError("Check decisions and inputs")
    for r in rows:
        if not urlsplit(r["url"]).hostname or urlsplit(r["url"]).scheme != "https":
            raise ValueError("Check provenance")
        if "runtime" in data:
            if (r["llama"] != positives(r["prior"]) or r["mention_llama"] != accepted(r)
                    or len(r["questions"]) != len(r["votes"])
                    or set(r["prior"].values()) - {"USE", "OTHER", "DOWN", "FAILED"}
                    or set(r["votes"]) - {"USE", "OTHER", "FAILED"}
                    or set(r["prior"]) != set(r["linear_scores"])
                    or {k for group in r["groups"] for k in group} != set(r["mention_linear_scores"])):
                raise ValueError("Check recorded votes")
        for key in LINEAR:
            threshold = learner.THRESHOLD if key == "linear" else mm.THRESHOLD
            scores = r[key + "_scores"]
            if any(not 0 <= v <= 1 for v in scores.values()) or r[key] != sorted(
                    k for k, p in scores.items() if p >= threshold):
                raise ValueError("Score and label disagree")
    if "alternate" in lock and data.get("expanded_reference") != alternative(rows, lock):
        raise ValueError("Check range sensitivity")
    if inputs is not None:
        for original, row in zip(inputs, rows, strict=True):
            if record(original, lock, row if "runtime" in data else None) != row:
                raise ValueError("Changed text, labels or predictions")


def alternative(rows, lock):
    return score([dict(r, expected=lock["alternate"].get(r["id"], r["expected"])) for r in rows], LINEAR)


def generate(path, lock, inputs, journal=None):
    rows = []
    methods = LINEAR
    data = dict(lock=sha(json.dumps(lock)), weights=model_hashes())
    if journal:
        methods += LLAMA
        captured = [json.loads(s) for s in journal.read_bytes().splitlines()]
        data.update(runtime=captured[0]["runtime"], prompts=study.identify())
        for row, item in zip(inputs, captured, strict=True):
            if (item["id"] != row["id"] or item["sha256"] != sha(row["text"])
                    or any(item[k] != data[k] for k in ("runtime", "prompts", "lock"))):
                raise ValueError("Mismatched first responses")
            rows.append(record(row, lock, item))
    else:
        rows = [record(row, lock) for row in inputs]
    data.update(scores=aggregate(rows, methods), details=rows)
    if "alternate" in lock:
        data["expanded_reference"] = alternative(rows, lock)
    validate(data, lock, inputs)
    with path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(data, out, indent=2)
        out.write("\n")


def show(report):
    for group, outcomes in report["scores"]["groups"].items():
        sample = outcomes["full"]
        print(group, sample["cases"], "cases, TP/FP/FN", " ".join(
            f"{k} {v['tp']}/{v['fp']}/{v['fn']}" for k, v in sample["methods"].items()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--inputs", action="store_true")
    args = parser.parse_args()
    inputs = study.sources() if args.record or args.inputs else None
    if args.record:
        generate(REPORT, LOCK, inputs, FOLDER / "first.jsonl")
    report = json.loads(REPORT.read_bytes())
    if "runtime" not in report:
        raise ValueError("Missing local model results")
    validate(report, LOCK, inputs)
    show(report)
