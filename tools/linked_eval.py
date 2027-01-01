"""Audit one proposed reading per question part. Always separate the two panels."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from linked_review import compare, expand, requests, score_one
from tools import coverage_eval as cpu, linked_panel as panel
from tools.alignment_eval import SETTINGS
from tools.linked_panel import DATA, PAIRS, digest, require

SCORES = DATA / "linked-scores.json"
RESULT = DATA / "linked-decisions.json"
METHODS = ("original", "wording", "linked")
PRIMARY = {"public": ("pair", "rivals"), "paired": ("three",)}


def evaluate(req, texts, row):
    require(digest([req.original, texts]) == row["input"], "Changed source")
    plain = expand(req.original)
    queries = list(dict.fromkeys((req.original, plain.variant, req.variant)))
    require([digest(q) for q in queries] == [r["query"] for r in row["forms"]], "Changed question")
    scores = {q: score_one(q, texts, r["raw"]) for q, r in zip(queries, row["forms"], strict=True)}
    attempts = []
    for direction in (1, -1):
        output = {}
        for name, cut in SETTINGS.items():
            keys = cpu.mapping([j for j in range(3) if j != cut][::direction])
            lines = {k: texts[j] for k, j in keys.items()}

            def read(part):
                def mapped(q):
                    return {k: scores[q][j] for k, j in keys.items()}
                return compare(part, lines, mapped(req.original), mapped(part.variant))

            alternative, linked = read(plain), read(req)
            output[name] = dict(picks=[keys.get(k) for k in (linked.earlier, alternative.proposed, linked.proposed)],
                                reason=linked.reason)
        attempts.append(output)
    require(attempts[0] == attempts[1], "Different choice in reverse order")
    return attempts[0]


def calculate(batch, signals):
    pairs = panel.paired(batch)
    require(batch.keys() == signals["public"].keys() and pairs.keys() == signals["paired"].keys(),
            "Incomplete comparison")
    return dict(public={k: [evaluate(expand(q), texts, signals["public"][k])] for k, (q, texts) in batch.items()},
                paired={k: [evaluate(req, texts, row) for req, row in
                             zip(requests(q), signals["paired"][k], strict=True)] for k, (q, texts) in pairs.items()})


def labels(key):
    public, paired = {}, {}
    for site, group in key["triples"].items():
        for i, g in enumerate(group, 1):
            public[f"{site}.{i}"] = [(g, {j-1 for n, j in key["indirect"][site] if n == i})]
    for site, group in json.loads(PAIRS.read_bytes()).items():
        for i, (_, _, grades, indirect) in enumerate(group, 1):
            paired[f"{site}.{i}"] = [(g, {g.index("D")} if n in indirect else set())
                                     for n, g in enumerate(grades, 1)]
    return dict(public=public, paired=paired)


def count(part, grade, left):
    text, implied = grade
    valid = {j for j in left if text[j] == "D"}
    implied = implied & left
    gap = all(text[j] == "I" for j in left)
    ids = part["picks"]
    require(len(ids) == len(METHODS) and all(j is None or type(j) is int and j in left for j in ids),
            "Invalid or withdrawn selection")
    metrics = [Counter(n=1, shown=int(k is not None), valid=int(k in valid), answerable=int(bool(valid)),
                       recognized=int(k in implied), implied=int(bool(implied)), gaps=int(gap),
                       unsupported=int(k is not None and gap)) for k in ids]
    for candidate in metrics[1:]:
        for metric in ("valid", "recognized", "unsupported"):
            delta = candidate[metric] - metrics[0][metric]
            candidate["lost_"+metric] = int(delta < 0)
            candidate["gained_"+metric] = int(delta > 0)
    return metrics


def totals(data, gold, omit=None):
    counts, changes = {}, []
    require(data.keys() == gold.keys(), "Missing panel")
    for group, items in gold.items():
        require(items.keys() == data[group].keys(), "Missing result")
        for item, parts in items.items():
            if item.split(".")[0] == omit:
                continue
            rows = data[group][item]
            require(len(rows) == len(parts) and all(r.keys() == SETTINGS.keys() for r in rows), "Missing part")
            for setting, cut in SETTINGS.items():
                left = {j for j in range(3) if j != cut}
                metrics = []
                for i, (row, grade) in enumerate(zip(rows, parts, strict=True), 1):
                    outcome = row[setting]
                    metrics.append(count(outcome, grade, left))
                    if len(set(outcome["picks"])) > 1:
                        changes.append([group, item, i, setting, grade[0], outcome["picks"], outcome["reason"]])
                for method, series in zip(METHODS, zip(*metrics, strict=True), strict=True):
                    observation = Counter()
                    for fact in series:
                        observation.update(fact)
                    if len(parts) > 1:
                        observation.update(complete=int(all(f["valid"] for f in series)),
                                           possible=int(all(f["answerable"] for f in series)),
                                           handled=int(all(f["valid"] or (f["gaps"] and not f["shown"]) for f in series)))
                    target = "primary" if setting in PRIMARY[group] else "controls"
                    for name in (setting, target):
                        counts.setdefault((group, name, method), Counter()).update(observation)
    return counts, changes


def goals(counts):
    def passes(group, setting):
        r = counts[group, setting, "linked"]
        old = counts[group, setting, "original"]
        return bool(r["shown"] and 100*r["valid"] >= 95*r["shown"]
                    and not r["lost_valid"] and not r["lost_recognized"]
                    and r["unsupported"] <= old["unsupported"])
    return {group: {k: passes(group, k) for k in (*settings, "primary")} for group, settings in PRIMARY.items()}


def run(folder=None, online=False, models=None, record=False):
    _, key = panel.locked()
    if record:
        require(folder and not RESULT.exists() and not models, "Single capture from local sources only")
    else:
        data = json.loads(RESULT.read_bytes())
    if folder or online:
        batch = panel.public(folder)
        scores = panel.score(batch, models) if models else json.loads(SCORES.read_bytes())
        current = calculate(batch, scores)
        if record:
            data = current
        else:
            require(current == data, "Decision drift")
    gold = labels(key)
    counts, changes = totals(data, gold)
    if record:
        with RESULT.open("x", encoding="utf-8", newline="\n") as out:
            out.write(json.dumps(data, indent=2)+"\n")
    return counts, changes, {site: totals(data, gold, site)[0] for site in panel.SITES}


def report(counts, changes, omitted):
    for group in PRIMARY:
        for setting in (*PRIMARY[group], "primary", "controls"):
            if setting == "three":
                continue
            for method in METHODS:
                r = counts[group, setting, method]
                print(group, setting, method, "{valid}/{shown} valid, {valid}/{answerable} found, "
                      "{recognized}/{implied} indirect, {unsupported}/{gaps} gap errors".format(**r),
                      "lost", r["lost_valid"], "complete", (r["complete"], r["possible"]) if group == "paired" else "-")
        for site, rows in omitted.items():
            r = rows[group, "primary", "linked"]
            print(group, "without", site, "{valid}/{shown} valid, {valid}/{answerable} found".format(**r))
    for row in changes:
        print(*row)
    print("Release conditions", goals(counts))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--online", action="store_true", help="recover public text and verify hashes")
    source.add_argument("--folder", type=Path, help="rebuild selection using the local research archive")
    parser.add_argument("--models", type=Path, help="recompute scores with the original CPU models")
    args = parser.parse_args()
    if args.models and not (args.folder or args.online):
        parser.error("Choose a text source when rerunning models")
    report(*run(args.folder, args.online, args.models))
