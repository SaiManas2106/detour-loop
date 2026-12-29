"""Separate identical ID sets from identical starting-point assignments."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.arrival_cases import cases
from tools.arrival_check import reader, VERSIONS


def measure():
    weights = reader.load()
    changes = Counter()
    retained = Counter()
    prior = Counter()
    families = set()
    for example in cases():
        families.add(example["family"])
        for name, draft, changed in example["edits"]:
            seen = []
            for _, predict in VERSIONS:
                source = example["source"]
                a, b = [predict(t, weights) for t in (source, draft)]
                comparison = reader.compare_draft(source, draft, a, b)
                if not comparison["hold"] or a["model"] != b["model"] or a["model"] != sorted(example["ids"]):
                    raise ValueError("Check hold or equipment", name)
                seen.append(comparison)
            prior[name + " / " + seen[0]["status"]] += 1
            result = seen[1]["approaches"]
            wanted = "changed" if changed else "matched"
            if name == "Starting points removed":
                wanted = "missing"
            if result["status"] != wanted or not result["same_ids"]:
                raise ValueError("Check assignment", name)
            expected = list(example["ids"])
            for index, row in enumerate(result["rows"]):
                draft_ids = [] if wanted == "missing" else [expected[1-index if changed else index]]
                if row != dict(label=example["paths"][index], source=[expected[index]], draft=draft_ids):
                    raise ValueError("Check explanation", name)
            if len(result["rows"]) != len(expected):
                raise ValueError("Missing explanation", name)
            (changes if changed else retained)[name] += 1
    return dict(patterns=len(families), id_sets_equal=sum(prior.values()), previous=dict(prior),
                changes=dict(changes), preserved=dict(retained))


if __name__ == "__main__":
    result = measure()
    filename = ROOT / "data" / "arrival-edits.json"
    if sys.argv[1:] == ["--record"]:
        with filename.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(result, out, indent=2)
            out.write("\n")
    if json.loads(filename.read_text(encoding="utf-8")) != result:
        raise ValueError("Edit results changed")
    print(result)
