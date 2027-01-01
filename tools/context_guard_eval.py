"""Audit context checks with identical inputs in both orders and each possible removal."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from context_guard import verify
from tools import context_panel as panel
from tools.context_panel import cpu, digest, require, DATA
from tools.witness_eval import judge, gate

SCORES = DATA / "context-scores.json"
RESULT = DATA / "context-decisions.json"
SETTINGS = dict(rivals=0, other=1, pair=2)


def evaluate(question, texts, signals, selected_only=False):
    require(digest([question, texts]) == signals["input"], "Changed source")
    attempts = []
    for order in (range(3), reversed(range(3))):
        keys = cpu.mapping(order)
        lines = {k: texts[j] for k, j in keys.items()}
        labels = {k: signals["proof"][j] for k, j in keys.items()}
        scores = cpu.select_values(signals, keys)
        row = {}

        def action(d):
            return [keys.get(d.line), d.status, d.basis]

        for name, removed in SETTINGS.items():
            lost = next(k for k, j in keys.items() if j == removed)
            result = verify(question, lines, scores, labels, lost)
            checked = result.checked
            if selected_only:
                from selected_context import after_selection
                checked = after_selection(result, lost)
                require(checked == result.current or
                        (result.prior.line == lost and checked.status == "abstain" and checked.line is None),
                        "Only defer a replacement after a selected loss")
            prior = action(result.prior)
            require(row.setdefault("original", prior) == prior, "Inconsistent predecessor")
            row[name] = dict(actions=[action(result.current), action(checked)], reasons=result.reasons if not selected_only or result.prior.line == lost else ())
        attempts.append(row)
    require(attempts[0] == attempts[1], "Different choice in reverse order")
    return json.loads(json.dumps(attempts[0]))


def calculate(batch, signals, selected_only=False):
    require(batch.keys() == signals.keys(), "Incomplete comparison")
    return {k: evaluate(q, ts, signals[k], selected_only) for k, (q, ts) in batch.items()}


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
            row = data[item]
            require(set(row) == {"original", *SETTINGS}, "Incomplete removal record")
            for c, cut in {"original": None, **SETTINGS}.items():
                left = [j for j in range(3) if j != cut]
                correct = {j for j in left if labels[j] == "D"}
                gap = all(labels[j] == "I" for j in left)
                indirect = {j for j in left if [n, j+1] in key["indirect"][s]}
                entry = row[c] if cut is not None else dict(actions=[row[c], row[c]])
                pair = judge(entry, left, correct, indirect, bool(correct), gap)
                add(c, pair)
                if cut is None:
                    continue
                add("all", pair)
                if c in ("pair", "rivals"):
                    add("paired", pair)
                if row["original"][0] == cut:
                    add("selected", pair)
                old, revised = entry["actions"]
                if revised != old:
                    require(old[0] in left and revised[0] is None and old[0] != row["original"][0]
                            and entry["reasons"], "Check changed decision")
                    changes.append((item, c, labels, old, revised, entry["reasons"]))
    return counts, changes


def report(results, changes):
    for name in ("original", "pair", "rivals", "paired", "other", "all", "selected"):
        for variant, row in zip(("prior", "context"), results[name], strict=True):
            print(name, variant,
                  "suggestions {valid}/{suggestions} recall {valid}/{answerable} requests {found}/{asked} "
                  "gaps {found}/{gaps} unsupported {unsupported} indirect {recognized}/{implied} "
                  "deferred {deferred}".format(**row))
    for change in changes:
        print("Changed", *change)
    print("Paired gates", gate(results["paired"]), "All removals preserved", gate(results["all"])["preserved"])


def run(folder=None, online=False, models=None, record=False):
    return run_study(panel, SCORES, RESULT, calculate, folder, online, models, record)


def run_study(study, scores_file, result_file, replay, folder, online, models, record):
    pages, key = study.locked()
    if record:
        require(folder and not result_file.exists() and not models, "Use original scores for the single capture")
    else:
        data = json.loads(result_file.read_bytes())
    if folder or online:
        batch = study.public(folder)
        scores = study.score(batch, models) if models else json.loads(scores_file.read_bytes())
        current = replay(batch, scores)
        if record:
            data = current
        else:
            require(data == current, "Context replay changed")
    counts, changes = totals(data, key)
    if record:
        with result_file.open("x", encoding="utf-8", newline="\n") as out:
            out.write("{\n"+",\n".join(json.dumps(k)+": "+json.dumps(row, separators=(",", ":"))
                       for k, row in data.items())+"\n}\n")
    report(counts, changes)
    for s in pages["panel"]:
        pair = totals(data, key, omit=s)[0]["paired"]
        print("Without", s, [(x["valid"], x["suggestions"], x["unsupported"]) for x in pair])
    return counts


def cli(execute, description, sites):
    parser = argparse.ArgumentParser(description=description)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--local", type=Path)
    source.add_argument("--online", action="store_true", help=f"Read {sites} public FAQ pages")
    parser.add_argument("--models", type=Path, help="Local weights and loopback service")
    args = parser.parse_args()
    if args.models and not (args.local or args.online):
        parser.error("Provide the original text to re-run models")
    execute(args.local, args.online, args.models)


if __name__ == "__main__":
    cli(run, __doc__, 6)
