"""Recount all challenges, or recheck frozen inputs with the original local models."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evidence_scope import challenge
from semantic_review import Verifier, pair
from tools import condition_panel as panel

PINS = {
    "semantic_models.py": "66b2af2f4a003cdc7fca1988f268f275814c2332159e83262271b00dde443c4a",
    "semantic_review.py": "8360f5a81734abf7a0e080ac740194b7990c759d8a2e832ffc6932ad573cc039",
    "evidence_scope.py": "94abfd277e83cc829fb686ea2b585302273f4b7822a59faba03b5b82ae42816d",
    "evidence_check.py": "eae12c8941bcdb3d36dc3317bbb4c8069de84b729515cbacd053329636e34e74",
    "tools/condition_panel.py": "dad6a453fc721691bb2ce39c6710a7d84a23f1f7f672b29a611acaa7145a0895",
    "tools/wide_eval.py": "e901debe68228620216d2eefb905b4153ac24cd4ed079c6a069dcb78cb353936",
    "tools/semantic_panel.py": "40c34e6fb474d693b0b2d8da7370a3c1cfe5e5acbf0485d8862eb5b7784b7814",
    "data/condition-key.json": "25ba39a70b96632dacf1fa034de323b7f67114796ab45b5346fbb497a7aa4004",
    "data/condition-panel.json": "58cf30ab10fb36c3dbdfaeb98ed24ae7330f719280e316f33abfd715d8e37503",
    "data/condition-cases.json": "f936ccd03c1f8b30f72314d5ce71ffad8fbaa3a34864e260a38033a250bb5191"
}
RECORD = panel.DATA / "condition-scores.json"
require = panel.require
CATEGORIES = ("time", "direction", "service", "access")


def locked():
    for path, digest in PINS.items():
        require(panel.digest((ROOT / path).read_text(encoding="utf-8")) == digest, "Changed input "+path)
    pages = json.loads(panel.PANEL.read_bytes())
    require(pages["sources"] == panel.SITES, "Check source sites")
    known = panel.prior()
    for site in panel.SITES:
        rows = pages["panel"][site]["rows"]
        require(len(rows) == panel.SIZE, "Missing source")
        for i, row in enumerate(rows):
            require(row["normalized"] not in known and 0 <= row["alternative"] < panel.SIZE
                    and row["alternative"] != i, "Repeated question or invalid competitor")
            known.add(row["normalized"])
    fiction = json.loads(panel.QUESTIONS.read_bytes())
    require(tuple(fiction) == CATEGORIES, "Missing condition group")
    for group in fiction.values():
        require(len(group) == 6, "Missing contrast")
        for item in group:
            require(len(set(item["sources"])) == len(item["questions"]) == 2
                    and sorted(item["answers"]) == [0,1], "Check both directions")
            for q in item["questions"]:
                key = panel.digest(panel.older.normalize(q))
                require(key not in known, "Repeated question")
                known.add(key)
    require(len(known) == 822, "Check duplicate screen")
    return pages, fiction


def inputs(pages, fiction, folder=None, read_sites=False):
    """Pass only text pairs into inference. Keep judgments for the separate grading pass."""
    groups = {}
    if read_sites:
        selected, sites = panel.select(folder)
        require(selected == pages, "A public source changed. Keep the original result.")
        for site, batch in sites.items():
            rows = pages["panel"][site]["rows"]
            groups[site] = [(q, [a, batch[rows[i]["alternative"]][1]]) for i, (q,a) in enumerate(batch)]
    for name, items in fiction.items():
        groups[name] = [(q, item["sources"]) for item in items for q in item["questions"]]
    return groups


def calculate(groups, verifier=None, stored=None):
    """Score each question and passage independently before reversing the selected source."""
    result = {}
    for name, batch in groups.items():
        result[name] = []
        for i, (q, lines) in enumerate(batch):
            if verifier is None:
                values = stored[name][i]["scores"]
            else:
                scores = verifier.scores(q, dict(enumerate(lines)))
                values = [list(scores[0]), list(scores[1])]
            decisions = [list(challenge(q, lines[j], lines[1-j], values[j], values[1-j])) for j in (0,1)]
            result[name].append(dict(scores=values, challenge=decisions))
    return result


def keys(fiction):
    labels = json.loads(panel.KEY.read_bytes())["pairs"]
    require(set(labels) == set(panel.SITES), "Check operator labels")
    for site, items in labels.items():
        require(len(items) == panel.SIZE and all(code in {"DI", "UI", "II", "DD"} for code in items),
                "Check operator judgments")
    for name, items in fiction.items():
        labels[name] = ["DI" if pos == 0 else "ID" for item in items for pos in item["answers"]]
    return labels


def grade(values, labels):
    require(set(values) == set(labels), "Different groups")
    stats = {}
    exceptions = {}
    for name, expected in labels.items():
        counts = Counter()
        changes = {}
        for index, (item, code) in enumerate(zip(values[name], expected, strict=True), 1):
            require(len(item["scores"]) == 2 and len(item["challenge"]) == 2, "Check both sides")
            for pos, (score, flags) in enumerate(zip(item["scores"], item["challenge"], strict=True)):
                pair(score)
                require(len(flags) == 2 and all(type(flag) is bool for flag in flags), "Check flags")
                counts["all_old"] += int(flags[0])
                counts["all_new"] += int(flags[1])
            counts["all_questions"] += 1
            if code not in ("DI", "ID"):
                counts["excluded"] += 1
                continue
            old_true, new_true = item["challenge"][code.index("I")]
            old_false, new_false = item["challenge"][code.index("D")]
            counts.update(n=1, old_hits=int(old_true), hits=int(new_true), old_false=int(old_false),
                          false=int(new_false), gained=int(not old_true and new_true),
                          lost=int(old_true and not new_true), added_false=int(new_false and not old_false),
                          avoided_false=int(old_false and not new_false))
            issues = [reason for reason, active in (
                ("lost", old_true and not new_true), ("miss", not new_true),
                ("false", new_false), ("new false", new_false and not old_false)) if active]
            if issues:
                changes[index] = issues
        stats[name], exceptions[name] = counts, changes
    for name, group in (("public", panel.SITES), ("fictional", CATEGORIES)):
        total = Counter()
        for k in group:
            total.update(stats[k])
        stats[name] = total
    require(stats["public"]["n"] == 50 and stats["fictional"]["n"] == 48, "Changed coverage")
    return stats, exceptions


def target(counts):
    return counts["lost"] == 0 and counts["hits"] > 0 and 100*counts["hits"] >= 95*(counts["hits"]+counts["false"])


def verify(stored, groups, verifier=None):
    fresh = calculate(groups, verifier, stored)
    for name, items in fresh.items():
        require([v["challenge"] for v in stored[name]] == [v["challenge"] for v in items],
                "Changed decisions in "+name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--online", action="store_true", help="Read the four public sites and check all fingerprints")
    source.add_argument("--local", type=Path, help="Local snapshots instead of public sites")
    parser.add_argument("--models", type=Path, help="Recompute model decisions on the available sources")
    parser.add_argument("--record", action="store_true", help="One initial run on all fixed sources")
    args = parser.parse_args()
    pages, fiction = locked()
    read_all = bool(args.online or args.local)
    groups = inputs(pages, fiction, args.local, read_all)
    verifier = Verifier.open(args.models) if args.models else None
    if args.record:
        require(read_all and verifier and not RECORD.exists(), "Use all frozen sources once")
        values = calculate(groups, verifier)
        grade(values, keys(fiction))
        with RECORD.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{\n"+",\n".join(json.dumps(k)+":[\n"+",\n".join(json.dumps(row,separators=(",",":"))
                      for row in rows)+"\n]" for k,rows in values.items())+"\n}\n")
    else:
        values = json.loads(RECORD.read_bytes())
        verify(values, groups, verifier)
    stats, exceptions = grade(values, keys(fiction))
    print("Rechecked", sum(map(len,groups.values())), "questions, recounted all 108")
    for name, counts in stats.items():
        print(name, dict(counts))
        if name in ("public","fictional"):
            print("95% point target without a lost true challenge", target(counts))
    print("One-based case numbers", json.dumps(exceptions))


if __name__ == "__main__":
    main()
