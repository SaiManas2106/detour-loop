"""Recount all locked results. With local pages, also reproduce the selection and citation decisions."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import chain_eval as trial, chain_natural as natural
from tools.wording_panel import require

PINS = {
    "tools/chain_eval.py": "32bba803cb9ad57ecd5bedeb79e7b5022484421993e2ad7b7ecde889a060e54d",
    "tools/chain_natural.py": "c146129a81a461ca75f59f84d672a7a9198804aebd7ee0740bb78464cb3c775b",
    "data/chain-scores.json": "b7a8a5caed228ff9d45b9dd11bba7dba28039e91a36a4f8b716f6248240508a9",
    "data/chain-natural.json": "2a982e7176e464fa206e2dd676a485de080b6b958ae064a7acff9dfdf792b5e0"
}


def indirect(records, key):
    """Descriptive subgroup, counting only when the tagged line is still in the evidence."""
    counts = {"both": Counter(), "withdrawn": Counter()}
    for site, batch in records["joint"].items():
        for item in batch:
            for ids, outputs in zip(trial.COMBINATIONS, item["results"], strict=True):
                tally = counts["both" if len(ids) == 2 else "withdrawn"]
                for pos, index in enumerate(item["pair"]):
                    if pos in ids and [index+1, 1] in key["indirect"][site]:
                        tally.update(n=1, prior=int(outputs[1][pos] == pos), new=int(outputs[2][pos] == pos))
    return counts


def history_comparison(data, key):
    """Give the previous UI full credit for a surviving ID even when fresh scoring abstained."""
    counts = Counter()
    for site, batch in data["joint"].items():
        for item, cross in zip(batch, key["cross"][site], strict=True):
            i, j = item["pair"]
            labels = [key["triples"][site][i][0]+cross[0], cross[1]+key["triples"][site][j][0]]
            original = item["results"][0][1]
            for ids, outputs in zip(trial.COMBINATIONS, item["results"], strict=True):
                if len(ids) != 1:
                    continue
                for pair, before, previous, new in zip(labels, original, *outputs[1:], strict=True):
                    available = {before, previous}.intersection(ids)
                    was_good = any(pair[k] == "D" for k in available)
                    good = new is not None and pair[new] == "D"
                    counts.update(visible=len(available), useful=int(was_good),
                                  gained=int(good and not was_good), lost=int(was_good and not good))
    return counts


def audit(folder=None):
    trial.main.pinned(PINS)
    pages, key = trial.locked()
    data = json.loads(trial.RECORD.read_bytes())
    extra = json.loads(natural.RECORD.read_bytes())
    require(sum(map(len, data["joint"].values())) == 22, "Expected 22 exercises")
    for site, batch in data["primary"].items():
        for i, row in enumerate(batch, 1):
            for context in trial.CONTEXTS:
                old, _, new = row[context][:3]
                require(old == new or old[1] == "abstain" and new[1] == "inspect", "Replaced earlier decision")
            if row["parts"]:
                source = extra[f"{site}.{i}"]["rows"]
                require(source == [{f: part[f] for f in trial.base.FIELDS} for part in row["natural"]],
                        "Natural question model scores differ")
    primary = trial.base.grade(data, pages, key)
    stress = primary["stress"]["single"]
    require(tuple(stress[k] for k in ("n", "D", "I", "U", "answerable", "found", "indirect",
                                      "correct", "ask", "empty", "lost", "lost_requests"))
            == (140, 45, 9, 5, 72, 4, 6, 35, 45, 64, 0, 0), "Primary measures changed")
    print("Paired check", trial.base.last.metrics(stress))
    print("Release conditions", trial.base.last.decision(primary))
    composite = trial.combined(data, key)
    subset = indirect(data, key)
    history = history_comparison(data, key)
    require(history == dict(visible=24, useful=23, gained=6, lost=0), "Earlier visible references changed")
    print("Counting previous history", dict(history))
    for context, prior, expected, tagged in [
        ("both", (23, 24), (29, 31, 41, 2, 1, 0, 6, 0, 0), (3, 5, 6)),
        ("withdrawn", (5, 5), (29, 31, 41, 46, 45, 0, 24, 25, 23), (1, 5, 6))
    ]:
        old, new = (composite[context][name] for name in ("whole", "parts"))
        require((old["useful"], old["proposed"]) == prior, "Incorrect reference")
        require(tuple(new[k] for k in ("useful", "proposed", "available", "gap", "unresolved", "lost",
                                       "added", "carried", "carried_good")) == expected, "Part counts changed")
        require(tuple(subset[context][k] for k in ("prior", "new", "n")) == tagged, "Indirect count changed")
        print(context, "earlier", prior, "new", dict(new), "indirect", dict(subset[context]))
    natural.report(extra)
    if folder:
        groups = trial.select(pages, folder)
        require(data == trial.calculate(groups, saved=data), "Primary replay differs")
        require(extra == natural.evaluate(groups, saved=extra), "Natural replay differs")
        print("Reproduced source selection and citation decisions")
    print("70 questions, 22 constructed exercises, 3 natural splits verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path)
    audit(parser.parse_args().local)
