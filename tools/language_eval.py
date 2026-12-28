"""Reproduce the frozen English equipment-reference comparison offline."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import re

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import language
from tools import legacy_language

DATA = ROOT / "data"
RESULTS = DATA / "language-results.json"
SAMPLES = {
    "passenger-eval": "6a5f144ac280c7836f2d32eadcd2257e0d4758807d13d7e805f015cb0e4abde8",
    "english-final": "5e594d6c8c84026138da1910aaec28ca6f53f4a237ac2a89ab38763918145932",
    "english-dev": "1c507517e6ddc63a1aad4a478bb1c24e196382dda8e13249a3059d51ff6d298d",
    "external-dev": "55be014abd9cf608cd8d2b8caf8e85be4746cd68e49ef83c0d167e7e5f87a7d3",
    "english-test": "1e141de0353fe729aa1a942ac68bde3668e3ad6ec4afce03deae314382abaa3b",
    "external-test": "3e5cc5a9946ca567d6abd506710344f7fe86c85b5883b9709f197483997e234d",
}
ACTIVE = language.RX
FIRST = {k:re.compile(v, re.I) for k,v in json.loads(
    (ROOT / 'tools' / 'first_language.json').read_text(encoding="utf-8")).items()}
SECOND = {k:re.compile(v, re.I) for k,v in json.loads(
    (ROOT / 'tools' / 'second_language.json').read_text(encoding="utf-8")).items()}
THIRD = {k:re.compile(v, re.I) for k,v in json.loads(
    (ROOT / 'tools' / 'third_language.json').read_text(encoding="utf-8")).items()}
FOURTH = {k:re.compile(v, re.I) for k,v in json.loads(
    (ROOT / 'tools' / 'fourth_language.json').read_text(encoding="utf-8")).items()}
METHODS = ("legacy", "literal", "upgraded")


def load(stem):
    raw = (DATA / f"{stem}.json").read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != SAMPLES[stem]:
        raise ValueError(f"{stem}: sample differs from the frozen SHA-256.")
    rows = json.loads(raw)
    if len({row["id"] for row in rows}) != len(rows):
        raise ValueError(f"{stem}: duplicate case IDs.")
    return rows


def predict(row):
    text, source = row["text"], row["lift"]
    own = language.canonical(source, source)
    expected = {language.canonical(code, source) for code in row["expected"]}
    if not own or "" in expected:
        raise ValueError(f"{row['id']}: invalid labeled equipment ID.")
    detail = dict(id=row["id"], expected=sorted(expected - {own}))
    references = {
        "legacy": legacy_language.references(text),
        "literal": language.references(text, source, literal=True, rules=ACTIVE),
        "upgraded": list(language.references(text, source, rules=ACTIVE)),
    }
    for method, refs in references.items():
        found = set()
        for ref in refs:
            start, size = ref["offset"], ref["length"]
            if not (0 <= start < start + size <= len(text)):
                raise ValueError(f"{row['id']} {method}: out-of-bounds evidence {ref}.")
            raw = text[start:start + size]
            # The original reader knows only digits. Never credit it with an EL prefix.
            target = ref["to"]
            if method == "legacy":
                valid = raw == target and raw.isdigit()
            else:
                target = language.canonical(target, source)
                valid = raw == raw.strip() and language.canonical(raw, source) == target
            if not valid or not target:
                raise ValueError(f"{row['id']} {method}: evidence {raw!r} disagrees with {ref}.")
            found.add(target)
        detail[method] = sorted(found - {own})
    # Keep every occurrence, including repeats and self, for browser offset checks.
    detail["references"] = references["upgraded"]
    return detail


def metrics(details, method):
    tp = fp = fn = false_alerts = 0
    failed = []
    for detail in details:
        expected, found = set(detail["expected"]), set(detail[method])
        tp += len(expected & found)
        fp += len(found - expected)
        fn += len(expected - found)
        if found != expected:
            failed.append(detail["id"])
        if found and not expected:
            false_alerts += 1
    return dict(
        exact=len(details) - len(failed), tp=tp, fp=fp, fn=fn,
        precision=round(tp / (tp + fp), 6) if tp + fp else None,
        recall=round(tp / (tp + fn), 6) if tp + fn else None,
        false_alerts=false_alerts, failed_ids=failed,
    )


def evaluate(stem):
    details = [predict(row) for row in load(stem)]
    positives = sum(bool(detail["expected"]) for detail in details)
    return dict(
        sample_sha256=SAMPLES[stem], cases=len(details),
        positives=positives, negatives=len(details) - positives,
        links=sum(len(detail["expected"]) for detail in details),
        metrics={method: metrics(details, method) for method in METHODS},
        details=details,
    )


def main():
    global ACTIVE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="Create the first record only if absent")
    version = parser.add_mutually_exclusive_group()
    version.add_argument("--second", action="store_true", help="Reproduce second frozen reader")
    version.add_argument("--third", action="store_true", help="Reproduce the 80-message reader")
    version.add_argument("--fourth", action="store_true", help="Reproduce the first regression run")
    version.add_argument("--current", action="store_true", help="Verify the current regression run")
    args = parser.parse_args()
    if args.current or args.fourth:
        path=DATA/"language-regression.json"
        ACTIVE=language.RX if args.current else FOURTH
    elif args.third:
        path,ACTIVE=DATA/"language-passenger.json",THIRD
    elif args.second:
        path,ACTIVE=DATA/"language-current.json",SECOND
    else:
        path,ACTIVE=RESULTS,FIRST
    if args.record and path.exists():
        parser.error("The first run already exists. Omit --record to reproduce it.")
    if not args.record and not path.is_file():
        parser.error("No results yet. Use --record after freezing the reader.")
    report = {"sets": {stem: evaluate(stem) for stem in SAMPLES if args.current or args.fourth or args.third or (stem != "passenger-eval" and (args.second or stem != "english-final"))}}
    if args.current:
        # The task excludes the source ID. Updated outage detection may drop
        # mentions of the source itself. Compare every other ID and span.
        expected=json.loads(path.read_text(encoding="utf-8"))
        for name,group in report["sets"].items():
            for case,past,now in zip(load(name),expected["sets"][name]["details"],group["details"],strict=True):
                own=language.canonical(case["lift"],case["lift"])
                for detail in (past,now):
                    detail["references"]=[r for r in detail["references"] if r["to"]!=own]
        if report!=expected:
            raise SystemExit("Current reader changed prior non-self predictions.")
        print("Verified 269 current ID sets and non-self spans against the fourth reader.")
        return
    output = (json.dumps(report, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    if args.record:
        with path.open("xb") as stream:
            stream.write(output)
    elif output != path.read_bytes().replace(b"\r\n", b"\n"):
        raise SystemExit("Results differ from the first run. Inspect changes separately.")
    for stem, sample in report["sets"].items():
        print(stem, sample["cases"], "cases,", sample["links"], "expected links")
        for method, score in sample["metrics"].items():
            print(" ", method, score)
    print("Recorded" if args.record else "Reproduced", path.name)


if __name__ == "__main__":
    main()
