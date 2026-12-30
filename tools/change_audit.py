"""Replay locked changes and separate historical questions from present predictions."""
import argparse
from itertools import groupby
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import revision_check
from tools import change_sources as source, update_audit as update

nv = update.nv
LOCK = "acae02ff1bef43edf3aa1b3761fbce03f8f41bd3c9cf88af7edfe8727e686de1"
RESULT_LOCK = "ce7455821cdd2c5524f599f602fa22a6a3a667cb773923a61b5f73ffa88d2375"


def replay(labels, folder, history=False):
    if nv.reader_digest() != nv.READER:
        raise ValueError("Check frozen reader")
    inputs = json.loads((folder / source.FILE).read_bytes())
    if history:
        flags = list(source.flags(inputs, source.earlier(folder)))
        if flags != [x["flags"] for x in labels]:
            raise ValueError("Overlap flags changed")
    weights = nv.field.p.reader.load()
    observed = {}
    for ref, (key, ts, h, b, facility) in zip(labels, inputs, strict=True):
        text = h + "\n" + b
        digest = source.lamp.digest(text)
        if ((key, ts, digest) != (ref["id"], ref["modified"], ref["digest"])
                or source.lamp.digest(str(facility)) != ref["facility"]
                or source.pattern(text) != ref["pattern"]
                or any(n not in text for n in ref["expected"] + ref["affected"])):
            raise ValueError("Check source identity, order or reference")
        if digest not in observed:
            observed[digest] = {name: update.read(text, fn, weights)
                                for name, fn in nv.panel.operators.VERSIONS.items()}
    return observed


def saved():
    labels = update.checked(source.LABELS, LOCK)
    packet = update.checked(source.RESULTS, RESULT_LOCK)
    if {r["digest"] for r in labels} != packet.keys():
        raise ValueError("Check coverage of locked versions")
    return [(ref, packet[ref["digest"]]) for ref in labels]


def frame(ref, out):
    # No station inference or use of labels. Do not mix alerts or transfer across changed facility keys.
    result = out["current"]
    return dict(scope=("MBTA", "station unspecified", str(ref["id"]), ref["facility"]),
                modified=ref["modified"], passenger=result["passenger"], affected=result["affected"])


def series(rows):
    for key, group in groupby(rows, lambda pair: pair[0]["id"]):
        copies = list(group)
        checks = revision_check.timeline([frame(*pair) for pair in copies])
        yield key, copies, checks


def transitions(rows):
    counts, roles = Counter(), {k: Counter() for k in revision_check.ROLES}
    for _, copies, checks in series(rows):
        for i, current in enumerate(checks[1:], 1):
            counts["pairs"] += 1
            prev, new = copies[i-1][0], copies[i][0]
            counts["wording"] += prev["digest"] != new["digest"]
            counts["identity"] += current["reset"]
            if current["reset"]:
                continue
            counts["conflicts"] += bool(current["conflicts"])
            counts["new_conflicts"] += bool(set(current["conflicts"]) - set(checks[i-1]["conflicts"]))
            counts["with_question"] += any(current[role]["check"] for role in roles)
            for role, tally in roles.items():
                key = "affected" if role == "affected" else "expected"
                old_ids, new_ids = set(prev[key]), set(new[key])
                ids = set(current[role]["current"])
                missing = (old_ids & new_ids) - ids
                prior = set(checks[i-1][role]["current"])
                questions = set(current[role]["check"])
                removed = old_ids - new_ids
                tally["still_named_missed"] += len(missing)
                tally["lost_now"] += len(missing & prior)
                tally["missed_twice"] += len(missing - prior)
                tally["questions"] += len(questions)
                tally["still_named_check"] += len(questions & new_ids)
                tally["removed_check"] += len(questions & removed)
                tally["other_check"] += len(questions - new_ids - removed)
                tally["removed"] += len(removed)
                tally["missed_removal"] += len(removed - questions)
    return counts, roles


def groups(rows):
    return {"all": rows, "first per pattern": update.first(rows, "pattern"),
            "no overlap detected": [pair for pair in rows if not pair[0]["flags"]],
            "strict": update.subsets(rows)["strict"]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--history", action="store_true")
    args = cli.parse_args()
    if args.history and not args.captures:
        cli.error("--history needs --captures")
    if nv.reader_digest() != nv.READER:
        raise ValueError("Reader drift")
    rows = saved()
    if args.captures:
        actual = replay([x for x, _ in rows], args.captures, args.history)
        if actual != update.checked(source.RESULTS, RESULT_LOCK):
            raise ValueError("First results changed")
        raw = json.loads((args.captures / source.FILE).read_bytes())
        for (_, _, h, b, _), (_, result) in zip(raw, rows, strict=True):
            read = revision_check.extract(h + "\n" + b)
            if any(read[k] != result["current"][k] for k in revision_check.ROLES):
                raise ValueError("Desk reading differs from recorded predictions")
    for group, items in groups(rows).items():
        for role, counts in update.roles(items).items():
            print(group, len(items), role, nv.line(counts, "before"), "->", nv.line(counts, "current"),
                  "lost", counts["lost"], "gained", counts["gained"])
    changes, roles = transitions(rows)
    print("Within alert", dict(changes))
    for role, counts in roles.items():
        print(role, dict(counts))
    print("Familiar operator only. No historical question counted as a prediction.")


if __name__ == "__main__":
    main()
