"""Separate recommendations from affected IDs and simulated editorial decisions."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import operator_gate, prose_audit
from tools.agency_eval import interval
import assistance_review as reader


def labels():
    prior, _ = prose_audit.audit()
    for name in ("assistance-sources", "assistance-transfer", "assistance-dsb"):
        operator_gate.screen_batch(prior, prose_audit.read(name))
    rows = prose_audit.read("assistance-regions")
    for item, grade in zip(rows, operator_gate.screen_batch(prior, rows), strict=True):
        if grade["review"] != item["review"] or (item["section"] == "new") != (not grade["review"]):
            raise ValueError("Check prior exposure of " + item["id"])
    return rows


def replay(folder, rows, predict):
    inputs = json.loads((folder / "regional29.json").read_bytes())
    observed = []
    weights = reader.load()
    for label, src in zip(rows, inputs, strict=True):
        t = src["text"]
        if (src["id"] != label["id"] or prose_audit.digest(t) != label["sha256"]
                or prose_audit.role_audit.fingerprint(src) != label["normalized"]):
            raise ValueError("Check captured source " + label["id"])
        result = predict(t, weights)
        ids = sorted(result["model"])
        evidence = {k: result["evidence"][k] for k in ids}
        down = result["affected"]
        for key, (a, b) in list(evidence.items()) + [(r["id"], r["span"]) for r in down]:
            if unicodedata.normalize("NFKC", t[a:b]).upper() != key:
                raise ValueError("Check ID offset " + label["id"])
        # Use the same ID comparison that the desk calls, one proposed number at a time.
        proposals = sorted(set(label["expected"] + label["affected"]))
        warnings = []
        for key in proposals:
            if key not in unicodedata.normalize("NFKC", t).upper():
                raise ValueError("Proposal is missing from source " + label["id"])
            decision = reader.compare(result, [key])
            if decision["hold"] and key in decision["affected"]:
                warnings.append(key)
        observed.append(dict(id=label["id"], recommendations=evidence,
                             affected=down, proposals=proposals, warned=warnings))
    return observed


def measure(pairs):
    correct = extra = missed = exact = down = down_extra = down_missed = false = 0
    for label, observed in pairs:
        actual = set(observed["recommendations"])
        expected = set(label["expected"])
        unavailable = set(label["affected"])
        probes = sorted(expected | unavailable)
        warned = set(observed["warned"])
        outages = {r["id"] for r in observed["affected"]}
        if (label["id"] != observed["id"] or unavailable & expected
                or probes != observed["proposals"] or warned != outages.intersection(probes)):
            raise ValueError("Check pairing or recorded warnings")
        correct += len(actual & expected)
        extra += len(actual - expected)
        missed += len(expected - actual)
        exact += actual == expected
        down += len(warned & unavailable)
        down_missed += len(unavailable - warned)
        down_extra += len(outages - unavailable)
        false += len(warned & expected)
    predictions, truth = correct + extra, correct + missed
    return dict(n=len(pairs), correct=correct, extra=extra, missed=missed, exact=exact,
                precision=correct/predictions if predictions else None,
                recall=correct/truth if truth else None,
                precision_interval=interval(correct, predictions), recall_interval=interval(correct, truth),
                warnings=down, unflagged=down_missed, extra_affected=down_extra,
                control_warnings=false, controls=truth)


def summarize(rows, observed):
    groups = defaultdict(list)
    for label, result in zip(rows, observed, strict=True):
        groups[label["section"], label["agency"]].append((label, result))
    summary = {}
    for (section, agency), group in groups.items():
        first = {}
        for label, result in group:
            first.setdefault(label["family"], (label, result))
        summary[section + "/" + agency] = dict(all=measure(group), first=measure(list(first.values())))
    return summary


def lost(rows, first, latest):
    dropped = []
    for label, a, b in zip(rows, first, latest, strict=True):
        if not label["id"] == a["id"] == b["id"]:
            raise ValueError("Unpaired predictions")
        for field, role in (("expected", "recommendations"), ("affected", "warned")):
            for key in sorted((set(label[field]) & set(a[role])) - set(b[role])):
                dropped.append([label["id"], field, key])
    return dropped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--current", action="store_true")
    args = parser.parse_args()
    rows = labels()
    first = prose_audit.read("assistance-regions-first")
    record = prose_audit.read("assistance-regions-retest") if args.current else first
    predict = reader.predict if args.current else reader.predict_before_lists
    if args.captures and record["results"] != replay(args.captures, rows, predict):
        raise ValueError("Predictions changed")
    summary = summarize(rows, record["results"])
    if summary != record["summary"]:
        raise ValueError("Results changed")
    if lost(rows, first["results"], record["results"]):
        raise ValueError("Existing correct IDs or warnings lost")
    for key, stats in summary.items():
        r = stats["all"]
        if args.current and (r["extra"] or r["extra_affected"] or r["control_warnings"]):
            raise ValueError("New false positive in " + key)
        print(key, r["n"], "passages, correct / extra / missed", r["correct"], r["extra"], r["missed"],
              "warnings", r["warnings"], "of", r["warnings"]+r["unflagged"], "false", r["control_warnings"])


if __name__ == "__main__":
    main()
