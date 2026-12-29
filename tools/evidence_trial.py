"""Build the private evidence task. Score explicit local exports without contacting a server."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import followup, review_depth, wide_eval

# One of each challenge per condition per form. No repeat station within a form.
ORDER = ("canalR05", "summitQ02", "elmR05", "pierQ02", "marshR02", "larchR03")
KINDS = ("partial", "complete", "absent") * 2
ARMS = ("full", "pair")
RELEASE = "evidence-1"


def plan():
    groups = json.loads((ROOT / "data/review-depth.json").read_bytes())
    cases = {q["id"]: q for g in groups.values() for q in g["cases"]}
    if len(cases) != 85:
        raise ValueError("Check question set")
    prompts = {q["id"]: q for q in wide_eval.load("test")[1] + followup.prompts()[0]}
    pools, _ = followup.groups()
    tasks = []
    for i, key in enumerate(ORDER):
        row, question = cases[key], prompts[key]
        first, expected = row["choices"]["hybrid"], question["expected"]
        pool = pools[question["station"]][0]
        if (row["station"] != question["station"] or row["expected"] != expected or
                len(pool) != 12 or len(first) != 2 or not set(first + expected) <= set(pool) or
                review_depth.assess(first, expected)["status"] != KINDS[i]):
            raise ValueError("Challenge has changed")
        # No meaningful sequence numbers or indication of the number of required lines.
        ids = sorted(pool, key=lambda x: hashlib.sha256((RELEASE + "|" + x).encode()).digest())
        task = dict(station=question["station"].capitalize(), question=question["query"],
                    lines=[pool[k]["text"] for k in ids], pair=[ids.index(k) for k in first])
        tasks.append((task, sorted(ids.index(k) for k in expected)))
    if len({t["station"] for t, _ in tasks}) != 6:
        raise ValueError("Repeated station")
    return tasks


def payload(tasks):
    """The HTML contains only material a participant is allowed to see."""
    return dict(release=RELEASE, tasks=[task for task, _ in tasks])


def build(tasks):
    template = (ROOT / "web/evidence-trial.html").read_text(encoding="utf-8")
    if template.count("__EXERCISE__") != 1:
        raise ValueError("Check exercise template")
    body = json.dumps(payload(tasks), separators=(",", ":"), ensure_ascii=True).replace("<", r"\u003c")
    target = ROOT / "artifacts/Evidence-check.html"
    target.parent.mkdir(exist_ok=True)
    target.write_text(template.replace("__EXERCISE__", body), encoding="utf-8", newline="\n")
    return target


def arm(form, i):
    return ARMS[(i + int(form == "A")) % 2]


def score(record, tasks):
    if (not isinstance(record, dict) or set(record) != {"release", "form", "answers"}
            or record["release"] != RELEASE or record["form"] not in ("A", "B")
            or type(record["answers"]) is not list or len(record["answers"]) != len(tasks)):
        raise ValueError("Expected one complete evidence exercise")
    out = {k: Counter() for k in ARMS}
    for i, (row, (task, expected)) in enumerate(zip(record["answers"], tasks, strict=True)):
        if not isinstance(row, dict) or set(row) != {"step", "choice", "picked", "opened", "ms"}:
            raise ValueError("Invalid answer fields")
        key = arm(record["form"], i)
        ids, choice = row["picked"], row["choice"]
        visible = range(12) if key == "full" or row["opened"] else task["pair"]
        if (type(row["step"]) is not int or row["step"] != i or type(row["opened"]) is not bool
                or (key == "full" and row["opened"]) or type(row["ms"]) is not int
                or not 0 <= row["ms"] <= 86400000 or choice not in ("lines", "absent", "unsure")
                or type(ids) is not list or any(type(v) is not int or v not in visible for v in ids)
                or len(set(ids)) != len(ids) or bool(ids) != (choice == "lines")):
            raise ValueError("Invalid or impossible selection")
        counts = out[key]
        counts.update(decisions=1, ms=row["ms"], lines=len(visible), expanded=int(row["opened"]))
        if choice == "unsure":
            verdict = "unsure"
        elif not expected:
            verdict = "exact" if choice == "absent" else "unsupported"
            if verdict == "exact" and len(visible) < 12:
                counts["unverified_absence"] += 1
        elif choice == "absent":
            verdict = "unnecessary_deferral"
        elif sorted(ids) == expected:
            verdict = "exact"
        elif set(expected) - set(ids):
            verdict = "incomplete"
        else:
            verdict = "overselected"
        counts[verdict] += 1
    return out


def report(records, tasks):
    if not records:
        raise ValueError("Provide a complete exercise")
    forms = Counter()
    seen = set()
    totals = {k: Counter() for k in ARMS}
    for record in records:
        result = score(record, tasks)
        # Without identifiers, identical exports cannot establish two participants.
        fingerprint = json.dumps(record, sort_keys=True)
        if fingerprint in seen:
            raise ValueError("Duplicate export")
        seen.add(fingerprint)
        forms[record["form"]] += 1
        for key in ARMS:
            totals[key].update(result[key])
    for counts in totals.values():
        for field in ("exact", "incomplete", "unsupported", "overselected", "unnecessary_deferral",
                      "unsure", "unverified_absence"):
            counts.setdefault(field, 0)
        n = counts["exact"]
        counts["ms_per_exact"] = round(counts["ms"] / n) if n else None
        counts["verified_exact"] = n - counts["unverified_absence"]
    return dict(forms=dict(forms), balanced=forms["A"] == forms["B"], totals=totals,
                note="Local exports only. Verify consent and distinct readers before drawing conclusions.")


def workload():
    """Compare selective expansion with reading everything. The reference key simulates perfect triage."""
    results = {}
    for split in ("test", "follow"):
        rows = review_depth.replay(split)["cases"]
        scores = {}
        for mode in ("hybrid", "third", "combined"):
            first = expands = lines = absent = uncovered = 0
            for row in rows:
                opened = row["choices"][mode]
                outcome = review_depth.assess(opened, row["expected"])["status"]
                first += len(opened)
                lines += len(opened)
                if outcome != "complete":
                    expands += 1
                    extra = 12 - len(opened)
                    lines += extra
                    if outcome == "absent":
                        absent += extra
                    else:
                        uncovered += extra
            scores[mode] = dict(initial=first, expansions=expands, absent_extra=absent,
                                incomplete_extra=uncovered, total=lines, all_lines=len(rows) * 12)
        results[split] = scores
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", nargs="+", type=Path, help="Local exports kept outside Git")
    args = parser.parse_args()
    tasks = plan()
    if args.score:
        try:
            records = [json.loads(p.read_bytes()) for p in args.score]
            print(json.dumps(report(records, tasks), indent=2))
        except (ValueError, OSError, TypeError):
            parser.error("Incomplete, invalid or duplicate input. No partial results.")
        return
    print(json.dumps(workload()))
    print("Built", build(tasks).name, "for two balanced forms of six tasks. No human sessions scored.")


if __name__ == "__main__":
    main()
