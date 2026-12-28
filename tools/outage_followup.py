"""Replay the wider candidate test. Preserve the earlier predictions unchanged."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import outage_study as first
from outage_tokens import EXPANDED
from language import canonical

NEW = {
    "air": "a5750da7b0ec1a218e3b591e47289e7ffb6ca9fd4cfb645b3d9a29c69cf39544",
    "airus": "1b9ba02094ce5780ae9d1932f42412cc27b0c89cbb13da6be008aaac5b55e8f3",
    "uscampus": "dfd1fb309f40a07ffd6a545748862900837b8d06a03e6918bb607fa07481ac67",
    "sea": "69808c887ccd9a2de9a25ba1fc44b474489c15304b56a5ed7d856664336abca6",
}
METHODS = ("baseline", "narrow", "model", "linear_before", "trained")
REPORT = "outage-followup.json"


def originals():
    return first.sources({**first.SOURCES, **NEW})


def category(group, row):
    if group in first.SOURCES:
        return "retest_" + first.cohort(group, row["agency"])
    if group == "uscampus":
        return "new_campus"
    if group == "sea" or row["agency"].startswith("Greater Toronto Airports Authority"):
        return "additional_airport"
    return "new_airport"


def identify():
    return first.sha(json.dumps([first.thread_hash(), EXPANDED["mention"].pattern,
                                 EXPANDED["next"].pattern], ensure_ascii=True))


def ask(text, previous):
    if previous:
        result = {k: previous[k] for k in ("prior", "votes", "oversized")}
    else:
        result = first.ask(text)
        del result["times_ms"]
    narrow = first.role.contexts(text)
    more = {}
    for key, excerpts in first.role.contexts(text, EXPANDED).items():
        if narrow.get(key) == excerpts:
            continue
        try:
            more[key] = first.role.classify(excerpts)
        except first.local.LocalError:
            more[key] = "FAILED"
    result["additional"] = more
    return result


def build(group, row, answers):
    text = row["text"]
    before = first.role.contexts(text)
    after = first.role.contexts(text, EXPANDED)
    added = {k for k, v in after.items() if before.get(k) != v}
    if (set(answers["additional"]) != added or set(answers["votes"]) != set(before)
            or set(answers["prior"]) != (set() if answers["oversized"] else set(before))):
        raise ValueError("Check question reuse")
    combined = {k: answers["additional"][k] if k in added else answers["votes"][k] for k in after}
    linear = first.learner.predict(text, first.WEIGHTS, EXPANDED)
    return dict(id=row["id"], agency=row["agency"], station=row["station"], url=row["url"],
                cohort=category(group, row), sha256=first.sha(text), expected=sorted(canonical(k) for k in row["expected"]),
                template=first.sha(first.re.sub(r"\d+", "#", " ".join(text.lower().split()))),
                baseline=first.positives(answers["prior"]), narrow=first.positives(answers["votes"]),
                model=first.positives(combined), failure="FAILED" in combined.values(),
                linear_before=first.learner.predict(text, first.WEIGHTS)["model"],
                trained=linear["model"], scores=linear["scores"], evidence=linear["evidence"], **answers)


def breakdown(rows):
    s = first.summarize(rows, METHODS)
    s["questions"] = sum(len(r["scores"]) for r in rows)
    s["no_candidates"] = sum(not r["scores"] for r in rows)
    s["missed_candidates"] = sum(len(set(r["expected"]) - r["scores"].keys()) for r in rows)
    for name, old in (("model", "narrow"), ("trained", "linear_before")):
        lost = {r["id"]: sorted((set(r["expected"]) & set(r[old])) - set(r[name])) for r in rows}
        s["metrics"][name]["lost_vs_narrow"] = {k: v for k, v in lost.items() if v}
    return s


def aggregate(rows):
    result = {}
    for key in sorted({r["cohort"] for r in rows}):
        subset = [r for r in rows if r["cohort"] == key]
        unique = {}
        for r in subset:
            unique.setdefault(r["template"], r)
        result[key] = dict(all=breakdown(subset), one_per_template=breakdown(list(unique.values())))
    return result


def first_predictions():
    return {r["id"]: r for r in json.loads((first.DATA / "outage-first.json").read_bytes())["details"]}


def validate(report, inputs=None):
    rows = report["details"]
    frozen = first_predictions()
    if (report["inputs"] != {**first.SOURCES, **NEW} or report["prompts"] != identify()
            or report["runtime"]["digest"] != first.local.DIGEST
            or report["runtime"]["options"] != first.local.OPTIONS
            or report["weights"] != first.sha(json.dumps(first.WEIGHTS, sort_keys=True))
            or len({r["sha256"] for r in rows}) != len(rows) or len({r["id"] for r in rows}) != len(rows)
            or not set(frozen) <= {r["id"] for r in rows} or report["scores"] != aggregate(rows)):
        raise ValueError("Check follow-up study")
    for r in rows:
        prior = frozen.get(r["id"])
        if prior and any(prior[k] != r[k] for k in ("sha256", "url", "agency", "prior", "votes", "expected")):
            raise ValueError("Changed original prediction")
        merged = {**r["votes"], **r["additional"]}
        if (not r["url"].startswith("https://") or r["model"] != first.positives(merged)
                or set(merged) != set(r["scores"]) or r["failure"] != ("FAILED" in merged.values())
                or set(merged.values()) - {"USE", "OTHER", "DOWN", "FAILED"}
                or r["narrow"] != first.positives(r["votes"]) or r["baseline"] != first.positives(r["prior"])
                or r["trained"] != sorted(k for k, p in r["scores"].items() if p >= first.learner.THRESHOLD)):
            raise ValueError("Check model votes")
    if inputs:
        original = [(g, r) for g, batch in inputs.items() for r in batch]
        for (group, item), row in zip(original, rows, strict=True):
            votes = {k: row[k] for k in ("prior", "votes", "oversized", "additional")}
            if build(group, item, votes) != row:
                raise ValueError("Changed input or decision")


def capture(path, inputs):
    if path.exists():
        raise ValueError("Keep the first follow-up")
    frozen = first_predictions()
    runtime = first.local.identity()
    runtime.pop("prompt_sha256")
    journal = path.with_suffix(".jsonl")
    previous = {}
    if journal.exists():
        for line in journal.read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            if item["runtime"] != runtime or item["prompts"] != identify() or item["sha"] in previous:
                raise ValueError("Cannot reuse earlier response")
            previous[item["sha"]] = item["answers"]
    rows = []
    with journal.open("a", encoding="utf-8", newline="\n") as out:
        for group, items in inputs.items():
            for row in items:
                digest = first.sha(row["text"])
                if digest not in previous:
                    previous[digest] = ask(row["text"], frozen.get(row["id"]))
                    out.write(json.dumps(dict(sha=digest, runtime=runtime, prompts=identify(),
                                              answers=previous[digest])) + "\n")
                    out.flush()
                rows.append(build(group, row, previous[digest]))
            print("Checked", group, len(items), flush=True)
    report = dict(inputs={**first.SOURCES, **NEW}, runtime=runtime, prompts=identify(),
                  weights=first.sha(json.dumps(first.WEIGHTS, sort_keys=True)), scores=aggregate(rows), details=rows)
    validate(report, inputs)
    with path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true")
    parser.add_argument("--inputs", action="store_true")
    args = parser.parse_args()
    inputs = originals() if args.capture or args.inputs else None
    path = (first.INPUT if args.capture else first.DATA) / REPORT
    if args.capture:
        capture(path, inputs)
    report = json.loads(path.read_bytes())
    validate(report, inputs)
    first.show(report)
