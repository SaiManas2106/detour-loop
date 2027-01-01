"""Compare two readers on the exact same ranked candidates. No key reaches either reader."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sentence_witness import compare
from tools import witness_panel as panel, witness_retrieval as search
from tools.witness_panel import DATA, cpu, digest, require

STATION = DATA / "witness-station-scores.json"
FAQ = DATA / "witness-faq-scores.json"
REPLAY = DATA / "witness-reads.json"


def evaluate(q, texts, signals, indexes):
    require(digest([q, texts]) == signals["input"], "Question or text has changed")
    outcomes = []
    for order in (indexes, reversed(indexes)):
        keys = cpu.mapping(order)
        lines = {k: texts[j] for k, j in keys.items()}
        labels = {k: signals["proof"][j] for k, j in keys.items()}
        old, revised, marks = compare(q, lines, cpu.select_values(signals, keys), labels)
        details = {}
        for k, info in marks.items():
            if info.span:
                a, b = info.span
                require(0 <= a < b <= len(lines[k]), "Invalid evidence offsets")
            details[str(keys[k])] = [info.kind, *info.span]
        outcomes.append(dict(actions=[[keys.get(d.line), d.status, d.basis] for d in (old, revised)],
                             evidence=details))
    require(outcomes[0] == outcomes[1], "Different choice in reverse order")
    return outcomes[0]


def decisions(batch, signals, settings):
    require(batch.keys() == signals.keys() == settings.keys(), "Incomplete panel")
    return {key: {c: evaluate(q, texts, signals[key], indexes) for c, indexes in settings[key].items()}
            for key, (q, texts) in batch.items()}


def station_cases(table, labels):
    cases = {}
    for parent, key in labels.items():
        for i, target in enumerate(key["facts"], 1):
            part = f"{parent}.{i}"
            top = table[part]["meaning"][:3]
            cases[part] = dict(current=[0, 1])
            if target:
                cases[part]["withdrawn"] = [j for j, k in enumerate(top) if k != target][:2]
    return cases


def judge(outcome, indexes, correct, indirect, answerable, gap):
    """Use end-to-end availability, including retrieval misses, in the recall denominator."""
    def measure(action):
        j, status, _ = action
        require((j is None and status in ("ask", "abstain")) or
                (j in indexes and status == "inspect"), "Unknown or withdrawn suggestion")
        return Counter(n=1, suggestions=int(j is not None), valid=int(j in correct),
                       answerable=int(answerable), gaps=int(gap), asked=int(status == "ask"),
                       found=int(status == "ask" and gap), unsupported=int(j is not None and gap),
                       implied=int(bool(indirect)), recognized=int(j in indirect), deferred=int(status == "abstain"))
    old, new = map(measure, outcome["actions"])
    for column in ("valid", "found", "recognized"):
        new["lost_"+column] = int(old[column] and not new[column])
        new["gained_"+column] = int(new[column] and not old[column])
    return old, new


def score(scenarios, table, labels, key, omit=None):
    results = {}

    def add(name, pair):
        sums = results.setdefault(name, [Counter(), Counter()])
        for aggregate, row in zip(sums, pair, strict=True):
            aggregate.update(row)

    cases = station_cases(table, labels)
    require(scenarios["stations"].keys() == cases.keys(), "Missing question")
    for part, tests in cases.items():
        parent, i = part.split(".")
        target = labels[parent]["facts"][int(i)-1]
        top = table[part]["meaning"][:3]
        require(scenarios["stations"][part].keys() == tests.keys(), "Missing station setting")
        for c, indexes in tests.items():
            available = bool(target and c == "current")
            correct = {j for j in indexes if top[j] == target}
            implied = int(i) in labels[parent]["indirect"] and available
            # A sentinel outside every candidate list keeps a missed indirect answer in recall.
            implied_ids = (correct or {-1}) if implied else set()
            add(c, judge(scenarios["stations"][part][c], indexes, correct, implied_ids, available, not available))

    for site, batch in key["triples"].items():
        if site == omit:
            continue
        for n, triple in enumerate(batch, 1):
            item = scenarios["public"][f"{site}.{n}"]
            for c, indexes in cpu.CONTEXTS.items():
                correct = {j for j in indexes if triple[j] == "D"}
                implied = {j for j in indexes if [n, j+1] in key["indirect"][site]}
                gap = all(triple[j] == "I" for j in indexes)
                pair = judge(item[c], indexes, correct, implied, bool(correct), gap)
                add(c, pair)
                if c in ("pair", "rivals"):
                    add("paired", pair)
    return results


def gate(pair):
    old, new = pair

    def threshold(num, den):
        return bool(den and num*100 >= 95*den)

    return dict(precision=threshold(new["valid"], new["suggestions"]),
                requests=threshold(new["found"], new["asked"]),
                fewer_errors=new["unsupported"] < old["unsupported"],
                preserved=not any(new["lost_"+k] for k in ("valid", "recognized", "found")))


def report(results):
    for name, pair in results.items():
        for variant, row in zip(("prior", "witness"), pair, strict=True):
            print(name, variant,
                  "suggestions {valid}/{suggestions} recall {valid}/{answerable} requests {found}/{asked} "
                  "gaps {found}/{gaps} unsupported {unsupported} indirect {recognized}/{implied} "
                  "deferred {deferred}".format(**row))
        if name in ("current", "paired"):
            print(gate(pair), "lost", [pair[1]["lost_"+k] for k in ("valid", "recognized", "found")])


def run(folder=None, online=False, record=False, models=None):
    table, labels, _ = search.audit()
    _, key = panel.locked()
    data = {}
    if record:
        require(folder and not REPLAY.exists(), "Use the original snapshots once")
    else:
        data = json.loads(REPLAY.read_bytes())
    for name, batch, path in (("stations", panel.stations(), STATION),
                              ("public", panel.public(folder) if folder or online else None, FAQ)):
        if batch is None:
            continue
        settings = (station_cases(table, labels) if name == "stations"
                    else dict.fromkeys(batch, cpu.CONTEXTS))
        signals = panel.score(batch, models) if models else json.loads(path.read_bytes())
        current = decisions(batch, signals, settings)
        if record:
            data[name] = current
        else:
            require(data[name] == current, "Drift in " + name)
    results = score(data, table, labels, key)
    if record:
        with REPLAY.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(data, out, separators=(",", ":"), sort_keys=True)
            out.write("\n")
    report(results)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--local", type=Path)
    source.add_argument("--online", action="store_true", help="Read four public FAQ pages")
    parser.add_argument("--models", type=Path, help="Recompute with existing local weights and loopback service")
    args = parser.parse_args()
    run(args.local, args.online, models=args.models)
