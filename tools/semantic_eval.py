"""Score with two local cross-encoders, or recount from the numerical receipt. No new searches."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from semantic_review import Verifier, pair, preference, suggest
from tools import semantic_panel as panel

LABELS = ROOT / "data/semantic-labels.json"
RESULT = ROOT / "data/semantic-scores.json"
PINS = {
    "semantic_models.py": "66b2af2f4a003cdc7fca1988f268f275814c2332159e83262271b00dde443c4a",
    "semantic_review.py": "8360f5a81734abf7a0e080ac740194b7990c759d8a2e832ffc6932ad573cc039",
    "evidence_check.py": "eae12c8941bcdb3d36dc3317bbb4c8069de84b729515cbacd053329636e34e74",
    "data/semantic-panel.json": "f4d30e081432b25f30c6e6b651a41f90e0a438b9b42548842be448b50c7f4a55",
    "data/semantic-labels.json": "5a2a6c4ac24496fc62456ab8dfc8fb0bdafab7c325bfa761e319a1d05915887d",
}
require = panel.require


def locked():
    for path, pin in PINS.items():
        require(panel.digest((ROOT / path).read_text(encoding="utf-8")) == pin, "Changed file " + path)
    packet = json.loads(panel.PANEL.read_bytes())
    require(packet["sources"] == panel.SOURCES and len(packet["earlier"]) == 636, "Check source selection")
    known = set(packet["earlier"])
    for site in panel.SOURCES:
        rows = packet["panel"][site]["rows"]
        require(len(rows) == panel.SIZE, "Missing source")
        for i, row in enumerate(rows):
            require(row["normalized"] not in known, "Repeated question")
            known.add(row["normalized"])
            require(sorted(row["order"]) == list(range(panel.SIZE))
                    and row["competitor"] == next(j for j in row["order"] if i != j),
                    "Inconsistent lexical comparison")
    return packet["panel"]


def score(sources, verifier):
    """No label file, lexical ranking, IDs, warnings or metadata are passed to either model."""
    out = {}
    for site, batch in sources.items():
        answers = {i: a for i, (_, a) in enumerate(batch)}
        out[site] = []
        for i, (q, _) in enumerate(batch):
            values = verifier.scores(q, answers)
            out[site].append([list(values[j]) for j in answers])
        print(site, "scored", len(batch)**2, "pairs", flush=True)
    return out


def count(group, matrix, labels):
    stats = Counter()
    keys = []
    n = panel.SIZE
    require(len(group) == len(matrix) == len(labels) == n, "Partial matrix")
    for i, (row, values, label) in enumerate(zip(group, matrix, labels, strict=True)):
        require(len(values) == n and label in {"DI", "DD", "DU", "II"}, "Unexpected comparison")
        scores = {k: pair(v) for k,v in enumerate(values)}
        j = row["competitor"]
        incumbent, rival = scores[i], scores[j]
        choice = preference(incumbent, rival)
        for k,name in enumerate(("qnli", "mini")):
            stats[name+"_own"] += int(incumbent[k] > rival[k])
            stats[name+"_other"] += int(incumbent[k] < rival[k])
        a, b = i in row["warnings"], j in row["warnings"]
        stats["rule_own"] += int(not a and b)
        stats["rule_other"] += int(a and not b)
        stats["lexical_own"] += int(i == row["order"][0])
        stats["pairs"] += 1
        stats[choice] += 1
        if label == "DI":
            stats["clear"] += 1
            stats["old_gap"] += int(b)
            stats["old_false"] += int(a)
            stats["clear_"+choice] += 1
            stats["new_gap"] += int(not b and choice=="first")
            stats["new_false"] += int(not a and choice=="second")
        base = row["order"][:2]
        add = suggest(scores, base)
        extra = [] if add is None else [add]
        initial = base + row["extras"]
        integrated = suggest(scores, initial)
        final = initial + ([] if integrated is None else [integrated])
        for method, shown in (("two", base), ("three", row["order"][:3]), ("plus", base + extra),
                              ("matched", row["order"][:2+len(extra)]), ("old", initial), ("combined", final)):
            stats[method+"_found"] += int(i in shown)
            stats[method+"_lines"] += len(shown)
        stats["lost"] += int((i in base and i not in base + extra) or (i in initial and i not in final))
        keys.append((choice, add, integrated))
    return stats, keys


def report(scores):
    groups = locked()
    labels = json.loads(LABELS.read_bytes())["pairs"]
    require(groups.keys() == scores.keys() == labels.keys(), "Different operators")
    total, decisions = Counter(), {}
    for site, page in groups.items():
        counts, decisions[site] = count(page["rows"], scores[site], labels[site])
        total.update(counts)
        print(site, "published, competing, abstain", *(counts[k] for k in ("first","second","abstain")),
              "clear", *(counts[k] for k in ("clear_first", "clear_second", "clear_abstain")),
              "initial, plus, matched", *(counts[k] for k in ("two_found", "plus_found", "matched_found")))
    require(total["clear"] == 52 and total["pairs"] == 60 and total["lost"] == 0, "Review release gates")
    print(json.dumps(total, sort_keys=True))
    return total, decisions


def save(path, values):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write("{\n"+",\n".join(json.dumps(s)+":[\n"+",\n".join(json.dumps(row,separators=(",",":"))
                for row in rows)+"\n]" for s,rows in values.items())+"\n}\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--local", type=Path, help="Local snapshots only")
    source.add_argument("--online", action="store_true", help="Read four fixed public FAQ pages for the source check")
    parser.add_argument("--models", type=Path, help="Recompute all scores with verified local files")
    parser.add_argument("--record", action="store_true", help="Record a new evaluation once after freezing")
    args = parser.parse_args()
    locked()
    if args.online or args.local:
        sources = panel.loaded(args.local)
        print("All 60 pairs, fingerprints, eligibility and lexical challengers verified")
    if args.models:
        require(args.online or args.local, "Provide one source for the fresh calculation")
        require(not args.record or not RESULT.exists(), "Keep the original receipt")
        fresh = score(sources, Verifier.open(args.models))
        if args.record:
            save(RESULT, fresh)
        else:
            require(report(fresh) == report(json.loads(RESULT.read_bytes())), "Model decisions differ")
            print("Recomputed all decisions")
            return
    else:
        require(not args.record, "Recording needs local models")
    report(json.loads(RESULT.read_bytes()))


if __name__ == "__main__":
    main()
