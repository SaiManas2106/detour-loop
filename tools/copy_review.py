"""Recheck the numbered campus instructions and the familiar Toronto controls."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from notice_demo import inspect
from tools import copy_sources as source, update_audit as original

FEEDS = "d46aa5dc60f4cdb82f1de7c23ba0d38f742555c576fe586879f5dbdaddc06e6f"
REFERENCES = "48516f2c7b75843f98aeee6edfc859a0e09ce337db5f172bb1bbafc1944fb998"
VERSIONS = original.nv.panel.operators.VERSIONS
CHECKSUM = "d09487b42b77a03205b1eed6f53fbd5caa1449d81c7882a23bfc1bd329fd851b"


def probe(text, code):
    result = inspect(text, f"Use lift {code}.")
    answer = result["prose"]
    if answer is None:
        return dict(unavailable=True, direction_hold=bool((result.get("directions") or {}).get("hold")))
    return {key: answer[key] for key in ("draft", "blocked", "hold", "status")}


def replay(folder, manifest, labels):
    feeds, toronto = source.audit(folder)
    cases, inputs = source.supplements(folder, toronto)
    if cases != labels or feeds != manifest:
        raise ValueError("Check exact source fields and labels")
    source.screen(cases, inputs, folder)
    weights = source.field.p.reader.load()
    return {key: dict(digest=ref["sha256"],
                      readings={v: source.field.w.extract(text, reader(text, weights))
                                for v, reader in VERSIONS.items()},
                      drafts={code: probe(text, code)
                              for code in sorted(set(ref["expected"] + ref["affected"]))})
            for ref, (key, text) in zip(labels, inputs, strict=True)}


def counts(labels, results):
    if len(labels) != len(results) or {r["id"] for r in labels} != results.keys():
        raise ValueError("Missing or repeated source")
    totals = {}
    for ref in labels:
        group = ref["group"]
        output = results[ref["id"]]
        readings = output["readings"]
        if output["digest"] != ref["sha256"] or readings.keys() != VERSIONS.keys():
            raise ValueError("Changed source or missing version")
        for role, key in [("passenger", "expected"), ("affected", "affected")]:
            gold = set(ref[key])
            for version, reading in readings.items():
                predicted = set(reading[role])
                changes = set(readings["before"][role]) - predicted
                totals.setdefault((group, role, version), Counter()).update(
                    passages=1, correct=len(gold & predicted), extra=len(predicted - gold),
                    missed=len(gold - predicted), lost=len(gold & changes))
        if output["drafts"].keys() != set(ref["expected"] + ref["affected"]):
            raise ValueError("Missing draft")
        for code, result in output["drafts"].items():
            label = "closure" if code in ref["affected"] else "passenger"
            stat = totals.setdefault((group, "desk", label), Counter())
            stat["probes"] += 1
            if result.get("unavailable"):
                stat["unavailable"] += 1
                stat["direction_hold"] += int(result["direction_hold"])
                continue
            stat.update(exact_draft=int(result["draft"] == [code]),
                        exact_warning=int(code in result["blocked"]),
                        other_warning=int(bool(set(result["blocked"]) - {code})),
                        general_hold=int(result["hold"] and not result["blocked"]),
                        no_hold=int(not result["hold"]))
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record and (not args.captures or source.READINGS.exists()):
        parser.error("Recording requires original inputs and no prior results")
    if original.nv.reader_digest() != original.nv.READER:
        raise ValueError("Check frozen reader")
    manifest = original.checked(source.INDEX, FEEDS)
    labels = original.checked(source.LABELS, REFERENCES)
    print("Third feed search", source.totals(manifest))
    if args.captures:
        new = replay(args.captures, manifest, labels)
        if args.record:
            counts(labels, new)
            with source.READINGS.open("x", encoding="utf-8", newline="\n") as out:
                json.dump(new, out, indent=2)
                out.write("\n")
        if new != json.loads(source.READINGS.read_bytes()):
            raise ValueError("Check first outputs")
    results = original.checked(source.READINGS, CHECKSUM)
    for name, result in sorted(counts(labels, results).items()):
        print(*name, dict(result))
    print("Supplementary checks only. The new-operator passenger target remains separate.")


if __name__ == "__main__":
    main()
