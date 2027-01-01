"""Separate evidence ordering from automatic decisions. No retrieval or live model by default."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from reading_order import inspect
from tools import reading_panel as panel, context_guard_eval as base
from tools.alignment_eval import SETTINGS
from tools.reading_panel import cpu, DATA, digest, require

SCORES = DATA / "reading-order-scores.json"
RESULT = DATA / "reading-order-decisions.json"


def evaluate(q, texts, row):
    require(digest([q, texts]) == row["input"], "Changed source")
    attempts = []
    for direction in (1, -1):
        output = {}
        for name, cut in SETTINGS.items():
            keys = cpu.mapping([j for j in range(3) if j != cut][::direction])
            lines = {k: texts[j] for k, j in keys.items()}
            signals = tuple({k: row[field][j] for k, j in keys.items()}
                            for field in ("scores", "margins", "checks"))
            # The common CPU interface has a fourth map for search similarity.
            # Neither scorer uses it. Leave it empty per passage rather than running a search.
            signals += (dict.fromkeys(lines),)
            alignment = {k: row["alignment"][j] for k, j in keys.items()}
            pair = inspect(q, lines, signals, alignment)
            output[name] = [[keys[r.line], r.strong, [keys[k] for k in r.comparable]] for r in pair]
        attempts.append(output)
    require(attempts[0] == attempts[1], "Different choice in reverse order")
    return attempts[0]


def calculate(batch, signals):
    require(batch.keys() == signals.keys(), "Incomplete comparison")
    return {k: evaluate(q, texts, signals[k]) for k, (q, texts) in batch.items()}


def totals(data, key, omit=None):
    counts, changes = {}, []
    require(set(data) == {f"{s}.{n}" for s, group in key["triples"].items()
                          for n in range(1, len(group)+1)}, "Missing results")
    for s, group in key["triples"].items():
        if s == omit:
            continue
        for n, labels in enumerate(group, 1):
            item = f"{s}.{n}"
            row = data[item]
            require(row.keys() == SETTINGS.keys(), "Incomplete settings")
            for name, cut in SETTINGS.items():
                left = {j for j in range(3) if j != cut}
                correct = {j for j in left if labels[j] == "D"}
                gap = all(labels[j] == "I" for j in left)
                indirect = {j for j in left if [n, j+1] in key["indirect"][s]}
                require(len(row[name]) == 2, "Two methods required")
                for mode in ("first", "threshold"):
                    pair, ids = [], []
                    for j, strong, candidates in row[name]:
                        require(type(strong) is bool and j in left and set(candidates) <= left and
                                strong == bool(candidates) and (not strong or candidates[0] == j),
                                "Invalid candidate list")
                        k = j if strong or mode == "first" else None
                        ids.append(k)
                        pair.append(Counter(n=1, answerable=int(bool(correct)), shown=int(k is not None),
                                            valid=int(k in correct), implied=int(bool(indirect)),
                                            recognized=int(k in indirect), gaps=int(gap),
                                            unsupported=int(k is not None and gap)))
                    for metric in ("valid", "recognized"):
                        delta = pair[1][metric]-pair[0][metric]
                        pair[1]["lost_"+metric] = int(delta < 0)
                        pair[1]["gained_"+metric] = int(delta > 0)
                    if ids[0] != ids[1]:
                        changes.append([mode, item, name, labels, *ids])
                    settings = [name, "all"]
                    if name in ("pair","rivals"):
                        settings.append("paired")
                    for setting in settings:
                        for dst, src in zip(counts.setdefault((mode, setting), [Counter(), Counter()]), pair):
                            dst.update(src)
    return counts, changes


def goals(counts):
    old, new = counts["threshold", "paired"]
    return dict(precision=bool(new["shown"] and 100*new["valid"] >= 95*new["shown"]),
                indirect=new["recognized"] > old["recognized"],
                preserved=all(not counts[mode,"all"][1]["lost_"+k] for mode in ("threshold","first")
                              for k in ("valid","recognized")))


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
    for mode in ("first","threshold"):
        for setting in ("paired", "all"):
            for label, x in zip(("prior", "alignment"), counts[mode,setting]):
                print(mode, setting, label, "valid {valid}/{shown} recall {valid}/{answerable} "
                      "gaps {unsupported}/{gaps} indirect {recognized}/{implied}".format(**x),
                      "lost/gained", [(x["lost_"+m],x["gained_"+m]) for m in ("valid","recognized")])
        for site in pages["panel"]:
            pair = totals(data, key, omit=site)[0][mode, "paired"]
            print(mode, "without", site, [(x["valid"], x["shown"], x["recognized"]) for x in pair])
    print("Gates", goals(counts))
    for change in changes:
        print("Changed", *change)
    return counts


if __name__ == "__main__":
    base.cli(run, __doc__, 4)
