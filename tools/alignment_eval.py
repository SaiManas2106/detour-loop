"""Evaluate the frozen independent passage verifier on six unseen websites."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from aligned_evidence import assess
from tools import context_guard_eval as earlier, alignment_panel as panel
from tools.alignment_panel import DATA, cpu, digest, require
from tools.witness_eval import judge, gate

SCORES = DATA / "alignment-scores.json"
RESULT = DATA / "alignment-decisions.json"
SETTINGS = dict(three=None, pair=2, rivals=0, other=1)


def evaluate(question, texts, signals):
    require(digest([question, texts]) == signals["input"] and len(texts) == 3, "Changed source")
    attempts = []
    independent = {}
    for direction in (1, -1):
        output = {}
        for name, cut in SETTINGS.items():
            keys = cpu.mapping([j for j in range(3) if j != cut][::direction])
            lines = {k: texts[j] for k, j in keys.items()}
            labels = {k: signals["proof"][j] for k, j in keys.items()}
            alignment = {k: signals["alignment"][j] for k, j in keys.items()}
            old, new, values = assess(question, lines, cpu.select_values(signals, keys), labels, alignment)
            for k, value in values.items():
                require(independent.setdefault(keys[k], value) == value, "A competing line changed support")
            if old != new:
                require((old.status == "abstain" and new.status == "inspect")
                        or (old.status == "inspect" and new.status == "abstain"), "Unsafe override")
            output[name] = dict(actions=[[keys.get(d.line), d.status, d.basis] for d in (old, new)])
        attempts.append(output)
    require(attempts[0] == attempts[1], "Different choice in reverse order")
    return dict(cases=attempts[0], evidence=[round(independent[j], 6) for j in range(3)])


def calculate(batch, signals):
    require(batch.keys() == signals.keys(), "Incomplete comparison")
    return {k: evaluate(q, ts, signals[k]) for k, (q, ts) in batch.items()}


def totals(data, key, omit=None):
    counts, changes = {}, []
    require(set(data) == {f"{s}.{n}" for s, group in key["triples"].items()
                          for n in range(1, len(group)+1)}, "Missing results")

    def add(name, pair):
        for column, values in zip(counts.setdefault(name, [Counter(), Counter()]), pair, strict=True):
            column.update(values)

    for s, group in key["triples"].items():
        if s == omit:
            continue
        for n, labels in enumerate(group, 1):
            item = f"{s}.{n}"
            row = data[item]["cases"]
            require(row.keys() == SETTINGS.keys(), "Incomplete settings")
            for name, cut in SETTINGS.items():
                left = [j for j in range(3) if j != cut]
                correct = {j for j in left if labels[j] == "D"}
                gap = all(labels[j] == "I" for j in left)
                indirect = {j for j in left if [n, j+1] in key["indirect"][s]}
                entry = row[name]
                pair = judge(entry, left, correct, indirect, bool(correct), gap)
                add(name, pair)
                add("all", pair)
                if name in ("pair", "rivals"):
                    add("paired", pair)
                old, revised = entry["actions"]
                if revised != old:
                    changes.append((item, name, labels, old, revised))
    return counts, changes


def goals(counts):
    old, new = counts["paired"]
    return {**gate((old, new)), "indirect": new["recognized"] > old["recognized"],
            "all_preserved": gate(counts["all"])["preserved"]}


def run(folder=None, online=False, models=None, record=False):
    pages, key = panel.locked()
    if record:
        require(folder and not RESULT.exists() and not models, "Use original scores for the single capture")
    else:
        data = json.loads(RESULT.read_bytes())
    if folder or online:
        batch = panel.public(folder)
        scores = panel.score(batch, models) if models else json.loads(SCORES.read_bytes())
        current = calculate(batch, scores)
        if record:
            data = current
        else:
            require(data == current, "Evidence replay changed")
    counts, changes = totals(data, key)
    if record:
        with RESULT.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{\n"+",\n".join(json.dumps(k)+": "+json.dumps(row, separators=(",", ":"))
                       for k, row in data.items())+"\n}\n")
    for setting in (*SETTINGS, "paired", "all"):
        for label, row in zip(("prior", "alignment"), counts[setting], strict=True):
            print(setting, label, "suggestions {valid}/{suggestions} recall {valid}/{answerable} "
                  "requests {found}/{asked} gaps {found}/{gaps} unsupported {unsupported} "
                  "indirect {recognized}/{implied} deferred {deferred}".format(**row))
    for change in changes:
        print("Changed", *change)
    for s in pages["panel"]:
        pair = totals(data, key, omit=s)[0]["paired"]
        print("Without", s, [(x["valid"], x["suggestions"], x["unsupported"], x["recognized"]) for x in pair])
    print("Gates", goals(counts))
    return counts


if __name__ == "__main__":
    earlier.cli(run, __doc__, 6)
