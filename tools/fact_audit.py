"""Recount both frozen comparisons. Use --local to verify offsets against original pages as well."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import fact_eval as first, conflict_eval as second
from tools import gap_eval as gap, single_eval as single, coverage_eval as coverage
from tools import policy_eval as policy, chain_eval as chain, form_eval as form
from tools.wording_panel import require

PINS = {
    "tools/fact_eval.py": "894c4da0e442970bc8c6f85f175ab2911b6ac1ca9dd641612eeb29e672b687fc",
    "tools/conflict_eval.py": "8d60fb725df03934bf2a6054f37be98752c3414d81434c6d4eae0b0880c8b653",
    "data/fact-scores.json": "9387f0dc28fffebbd2fce1ea25d48bb68986d939695531878313cd7cc7c46f19",
    "data/conflict-scores.json": "c68eff363bab58c1a7177c5caaf359f54600cbba4ce3378cbe7c27079b4aacd5"
}

def fingerprints(pages, fields):
    return {row[k] for batch in pages["panel"].values() for row in batch["rows"] for k in fields}


def overlap():
    fields = ("a", "rival", "another")
    previous, seen = set(), set()
    for study in (gap, single, coverage, policy, chain, form, first, second):
        pages = json.loads(study.PANEL.read_bytes())
        questions = fingerprints(pages, ("q",))
        replies = fingerprints(pages, ("a",))
        texts = fingerprints(pages, fields)
        if study in (first, second):
            require(not (questions & seen or texts & previous), "Repeated question or passage")
            print(study.PANEL.name, "exact repeats from earlier batches",
                  len(questions & seen), "questions", len(replies & previous), "posted answers",
                  len(texts & previous), "distinct passages")
        previous.update(texts)
        seen.update(questions)


# Sensitivity check after inspecting full passages, separate from the locked primary comparisons.
CORRECTIONS = {
    "fact": [
        ("sara", 1, 2, "D"),  # The later wheelchair exclusion answers the question.
        ("heath", 6, 2, "D"),  # Advance booking advice expressly covers executive vehicles.
        ("heath", 6, 3, "U"),  # A business-only enquiry may not cover individual requests.
    ],
    "conflict": [
        ("bank", 3, 3, "D"),  # Additional coverage over the operator's policy is a concrete benefit.
    ],
}


def recount(study, data, pages, key):
    amended = deepcopy(key)
    for site, i, j, label in CORRECTIONS[study.PANEL.name.split("-")[0]]:
        row = amended["triples"][site][i-1]
        require(row[j-1] == "I", "Original key changed")
        amended["triples"][site][i-1] = row[:j-1]+label+row[j:]
    return study.grade(data, pages, amended)


def results(groups):
    return [(s["D"], s["D"] + s["I"] + s["U"], s["answerable"], s["lost"],
             s["unsupported"], s["empty"], s["correct"], s["ask"])
            for s in (groups["stress"]["prior"], groups["stress"]["single"])]


def audit(folder=None):
    first.main.pinned(PINS)
    overlap()
    for study in (first, second):
        pages, key = study.locked()
        data = json.loads(study.RECORD.read_bytes())
        if folder is not None:
            require(data == study.calculate(study.select(pages, folder), saved=data),
                    "Decision, order or offset drift")
        totals = study.grade(data, pages, key)
        alternate = recount(study, data, pages, key)
        if study is first:
            locked = [(57, 75, 84, 0, 10, 77, 39, 45), (55, 69, 84, 2, 7, 77, 39, 45)]
            adjusted = [(58, 75, 86, 0, 9, 75, 39, 45), (56, 69, 86, 2, 6, 75, 39, 45)]
            offsets = (69, 20, 17)
            losses = {("sara", 6, "three"), ("sara", 6, "pair"), ("apl", 9, "pair")}
        else:
            locked = adjusted = [(51, 67, 75, 0, 9, 58, 32, 39), (50, 64, 75, 1, 8, 58, 32, 39)]
            offsets = (64, 19, 14)
            losses = {("wind", 8, "three"), ("wind", 8, "pair")}
        require(results(totals) == locked and results(alternate) == adjusted, "Recount changed")
        spans = study.evidence_counts(data, key)
        require(tuple(spans[k] for k in ("suggested", "with_offsets", "passage_sufficient")) == offsets,
                "Evidence subset changed")
        removed = set()
        for site, batch in data.items():
            for i, row in enumerate(batch, 1):
                for context in study.CONTEXTS:
                    old, _, new = row[context][:3]
                    if old == new:
                        continue
                    require(old[0] is not None and new[:2] == [None, "abstain"], "Unexpected change")
                    if key["triples"][site][i-1][old[0]] == "D":
                        removed.add((site, i, context))
        require(removed == losses, "Changed losses")
        print(study.PANEL.name, "Passages with offsets", spans)
        for name, groups in (("Frozen", totals), ("Sensitivity", alternate)):
            gates = study.base.last.decision(groups)
            require(gates["fewer unsupported"] and not any(gates[k] for k in (
                "all successes kept", "suggestion precision", "request precision")), "Release decision changed")
            for method, row in groups["stress"].items():
                print(name, method, first.metrics(row))
        print("Withheld sufficient passages", sorted(removed), "Keep this comparison advisory")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path)
    audit(parser.parse_args().local)
