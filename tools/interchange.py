"""Audit published browser and standalone passenger lists without changing either reader."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import numbered_validation as nv, operator_check as browser

MATERIAL = browser.DATA / "relations"
PATHS = MATERIAL / "interchange-labels.json"
DIGEST = "d6257d4b6984e28080d7545d468d4e97aaf7ad09b44d07b7b89945675a5d1ce9"
METHODS = ("browser", "before", "current")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def paths():
    raw = PATHS.read_bytes().replace(b"\r\n", b"\n")
    require(nv.sha256(raw).hexdigest() == DIGEST, "Review reference paths from ca157d6")
    rows = json.loads(raw)
    for row in rows:
        union = {i for path in row["routes"] for i in path}
        require(sorted(union) == row["expected"] and row["subject"] not in union, "Check ordinary and alternative IDs")
    return {r["sha256"]: r for r in rows}


def check_inputs(study, replay):
    """Optional reproduction from full private paragraphs. The browser check includes JS parity."""
    require(browser.evaluate(True) == study, "Different browser result")
    weights = nv.field.p.reader.load()
    seen = set()
    for group in browser.LOCKS:
        for record in browser.source(group):
            text = record["text"]
            digest = nv.field.p.audit.digest(text)
            require(digest not in seen and digest in replay, "Unexpected input")
            seen.add(digest)
            for i, method in enumerate(METHODS[1:]):
                fn = nv.panel.operators.VERSIONS[method]
                got = nv.field.w.extract(text, fn(text, weights))["passenger"]
                require(got == replay[digest][i][0], "Different standalone result for " + record["id"])
    require(len(seen) == 24, "Check private inputs")


def compare(study, replay, refs):
    browser.verify(study)
    stats, differences, paths_seen = {}, [], set()
    total, coverage = Counter(), Counter()
    for name, group in study.items():
        counts = Counter()
        for row in group["details"]:
            digest = row["sha256"]
            truth = set(row["expected"])
            require(digest in replay and len(replay[digest]) == 2, "Missing paired reading")
            versions = (row["revised"], *(v[0] for v in replay[digest]))
            counts["n"] += 1
            counts["expected"] += len(truth)
            for key, raw in zip(METHODS, versions, strict=True):
                require(isinstance(raw, list) and all(type(x) is str and x for x in raw)
                        and raw == sorted(set(raw)), "Invalid IDs")
                got = set(raw)
                counts[key + "_correct"] += len(truth & got)
                counts[key + "_extra"] += len(got - truth)
                counts[key + "_missed"] += len(truth - got)
                counts[key + "_exact"] += got == truth
            visible, before, current = map(set, versions)
            counts["shared_extra"] += len((visible & current) - truth)
            counts["shared_missed"] += len(truth - (visible | current))
            counts["lost"] += len((truth & before) - current)
            counts["gained"] += len((truth & current) - before)
            if visible != current:
                counts["differ"] += 1
                differences.append((row["id"], sorted(visible - current), sorted(current - visible)))
            if digest in refs:
                ref = refs[digest]
                require(ref["original_id"] == row["id"] and ref["expected"] == row["expected"],
                        "Rediscovered source or reference differs")
                paths_seen.add(digest)
                coverage["routes"] += len(ref["routes"])
                coverage["excluded_links"] += len(truth)
                for key, raw in zip(METHODS, versions, strict=True):
                    coverage[key + "_complete"] += sum(set(p) <= set(raw) for p in ref["routes"])
                    coverage[key + "_ordinary"] += ref["subject"] in raw
        stats[name] = counts
        total.update(counts)
    require(set(refs) == paths_seen and len(paths_seen) == 2, "Missing previously seen Perth example")
    return dict(groups=stats, total=total, differences=differences, paths=coverage)


def verify(inputs=False):
    require(nv.reader_digest() == nv.READER, "Frozen reader changed")
    study = json.loads((browser.DATA / "operators-retest.json").read_bytes())
    replay = json.loads((MATERIAL / "replay.json").read_bytes())
    result = compare(study, replay, paths())
    if inputs:
        check_inputs(study, replay)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--inputs", action="store_true", help="Repeat inference and JS checks with private sources")
    result = verify(cli.parse_args().inputs)
    print("Previously seen passages only. Excluded from the unseen operator score.")
    for name, c in {**result["groups"], "All": result["total"]}.items():
        print(name, c["n"], "passages", c["expected"], "links", c["differ"], "differences")
        for key in METHODS:
            print(key, *(c[key + "_" + x] for x in ("correct", "extra", "missed", "exact")),
                  "correct / extra / missed / exact sets")
    print("ID, browser only, standalone only", result["differences"])
    print("Path components", dict(result["paths"]))
