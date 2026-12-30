"""Locate missed passenger IDs without altering the frozen pipeline or its inputs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import lift_document
import lift_reflow
import lift_relations
from tools import operator_panel as panel

RESULT = panel.cabins.LABELS.with_name("candidate-audit.json")


def references():
    cases = {}
    for path in (panel.field.LABELS, panel.operators.LABELS, panel.cabins.LABELS,
                 panel.street.LABELS, panel.scope.LABELS, panel.lamp.LABELS):
        for row in json.loads(path.read_bytes()):
            key = row.get("sha256") or row["digest"]
            if key in cases:
                raise ValueError("Repeated source")
            cases[key] = row["expected"]
    return cases


def candidates(text):
    """Probe two extractors independently. A matching code can still have the wrong role."""
    text = lift_reflow.unwrap(text)
    mentions = {code for m, *_ in lift_relations.analyze(text) for code, _, _ in m.units}
    bindings = {r.code for r in lift_document.bindings(lift_relations.fold(text))}
    return mentions | bindings


def replay(folder):
    sources = {}
    for filename in {v["file"] for v in panel.catalog().values()}:
        for row in json.loads((folder / filename).read_bytes()):
            key = panel.field.p.audit.digest(row["text"])
            if key in sources:
                raise ValueError("Duplicate input")
            sources[key] = row
    if sources.keys() != panel.catalog().keys():
        raise ValueError("Source versions changed")
    predictions = panel.outputs()
    weights = panel.field.p.reader.load()
    observed = {}
    for key, meta in panel.catalog().items():
        text = sources[key]["text"]
        if sources[key]["id"] != meta["key"]:
            raise ValueError("Changed source ID")
        for version, fn in panel.operators.VERSIONS.items():
            output = panel.field.w.extract(text, fn(text, weights))
            saved = predictions[key][1][version]
            if any(output[k] != saved[k] for k in saved):
                raise ValueError("Reader no longer reproduces archived output")
        observed[key] = sorted(candidates(text))
    return observed


def partition(expected, final, proposed):
    truth, emitted, visible = map(set, (expected, final, proposed))
    missed = truth - emitted
    return Counter(notices=1, expected=len(truth), correct=len(truth & emitted),
                   extra=len(emitted - truth), missed_with_candidate=len(missed & visible),
                   missed_no_candidate=len(missed - visible), correct_outside=len((truth & emitted) - visible))


def summary(observations):
    expected, predictions, items = references(), panel.outputs(), panel.catalog()
    if not observations.keys() == expected.keys() == predictions.keys() == items.keys():
        raise ValueError("Check coverage against registered sources")
    result = {}
    for key in items:
        group, out = predictions[key]
        options = observations[key]
        if (not isinstance(options, list) or not all(isinstance(s, str) and s for s in options)
                or options != sorted(set(options))):
            raise ValueError("Invalid candidate sets")
        bucket = result.setdefault(group, Counter())
        bucket.update(partition(expected[key], out["current"]["passenger"], options))
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    if args.record and not args.captures:
        cli.error("Supply original passages")
    if args.captures:
        observed = replay(args.captures)
        if args.record:
            with RESULT.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(observed, f, sort_keys=True, indent=2)
                f.write("\n")
        if observed != json.loads(RESULT.read_bytes()):
            raise ValueError("Frozen candidate evidence changed")
    for group, counts in summary(json.loads(RESULT.read_bytes())).items():
        print(group, dict(counts))
