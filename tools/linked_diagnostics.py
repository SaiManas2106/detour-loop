"""Describe the initial error pattern separately from the prospective transfer test."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import linked_eval as trial, linked_transfer as transfer


def inspect(batch):
    signals = json.loads(trial.SCORES.read_bytes())
    choices = json.loads(trial.RESULT.read_bytes())
    gold = trial.labels(trial.panel.locked()[1])
    trial.require(trial.calculate(batch, signals) == choices, "Changed decisions")
    paired = transfer.calculate(trial.panel.paired(batch), signals["paired"])
    reports = transfer.summarize(paired, gold["paired"])
    counts = Counter()
    mistakes = []
    for k, (q, texts) in batch.items():
        rank = transfer.audit_order(trial.expand(q), texts, signals["public"][k])
        labels, _ = gold["public"][k][0]
        for setting in trial.PRIMARY["public"]:
            left = [j for j in rank["order"][2] if j != trial.SETTINGS[setting]]
            pick = choices["public"][k][0][setting]["picks"][2]
            if pick is not None and labels[pick] != "D":
                mistakes.append([k, setting, pick, labels[pick]])
            if pick is None:
                if any(labels[j] == "D" for j in left):
                    counts["missed"] += 1
                    counts["missed_first"] += int(labels[left[0]] == "D")
                else:
                    counts["withheld_without_clear_answer"] += 1
    return dict(public=counts, mistakes=mistakes, paired=reports)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--online", action="store_true")
    source.add_argument("--folder", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(trial.panel.public(args.folder)), indent=2))
