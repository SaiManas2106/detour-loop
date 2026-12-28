"""Paired offline tests of notice recommendations and unnumbered review leads."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import context_reader
import notice_reader
from tools import warning_check

DATA = ROOT / "data"
BASE = notice_reader.load()
LATEST = context_reader.load()


def read(name):
    return json.loads((DATA / (name + ".json")).read_bytes())


def metrics(examples):
    correct = extra = missed = exact = 0
    for target, predicted in examples:
        correct += len(target & predicted)
        extra += len(predicted - target)
        missed += len(target - predicted)
        exact += target == predicted
    return dict(correct=correct, extra=extra, missed=missed, exact=exact,
                precision=round(correct/(correct+extra),5) if correct+extra else None,
                recall=round(correct/(correct+missed),5) if correct+missed else None)


def score(rows, *, preserve_times=True, candidate=None):
    results = []
    for r in rows:
        t = r["text"]
        before = notice_reader.predict(t, BASE)
        after = (candidate.predict(t,LATEST) if candidate else
                 context_reader.predict(t, LATEST, preserve_times=preserve_times))
        expected = set(r["expected"])
        if (set(before["model"]) & expected) - set(after["model"]):
            raise ValueError(f"Lost a previously correct link in {r['id']}")
        results.append(dict(id=r["id"], expected=sorted(expected), notice=before["model"],
                            context=after["model"], conflicts=[c["id"] for c in after["conflicts"]],
                            direction=r.get("direction"), spans=after["description_spans"]))
    return results


def report(rows):
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate case")
    summary = {k:metrics((set(r["expected"]),set(r[k])) for r in rows) for k in ("notice","context")}
    summary["cases"] = len(rows)
    summary["conflicts"] = [r["id"] for r in rows if r["conflicts"]]
    if any(r["direction"] is not None for r in rows):
        if not all(type(r["direction"]) is bool for r in rows):
            raise ValueError("Inconsistent direction labels")
        summary["descriptive"] = metrics(({1} if r["direction"] else set(), {1} if r["spans"] else set())
                                         for r in rows)
    summary["errors"] = [r for r in rows if r["context"] != r["expected"] or (
        r["direction"] is not None and r["direction"] != bool(r["spans"]))]
    return summary


def known(candidate=None):
    result = {}
    for region, files in [("Boston", ["real-boston", "real-recent", "real-network", "real-whole"]),
                          ("New York", ["external-dev","external-test"])]:
        rows = []
        for name in files:
            for r in read(name):
                # Full heading and body for the first two files. The others
                # already carry the passage to read. Never pass the source ID.
                text = r["text"]
                if name in {"real-boston","real-recent"}:
                    text = ((r.get("header") or "") + "\n" + text).strip()
                rows.append(dict(r, id=name+"-"+r["id"], text=text))
        result[region] = report(score(rows,candidate=candidate))
    return result


def source_check(name, *, preserve_times=False):
    labels = read(name)
    local = json.loads((ROOT / "artifacts" / (name+".json")).read_bytes())
    for r, entry in zip(local, labels, strict=True):
        item = r.copy()
        digest = hashlib.sha256(item.pop("text").encode()).hexdigest()
        if dict(item, sha256=digest) != entry:
            raise ValueError("Unexpected input")
    return score(local, preserve_times=preserve_times)


def validate(name, rows):
    labels = read(name)
    if len({x["sha256"] for x in labels}) != len(labels):
        raise ValueError("Repeated passage")
    for x, r in zip(labels, rows, strict=True):
        if any(x[k] != r[k] for k in ("id", "expected", "direction")):
            raise ValueError("Labels changed")
        if (set(r["notice"]) & set(x["expected"])) - set(r["context"]):
            raise ValueError("Lost a correct reference")
        if not all(0 <= a < b for a,b in r["spans"]):
            raise ValueError("Invalid source offsets")
    return report(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", action="store_true")
    parser.add_argument("--first", choices=["development","transfer"])
    args = parser.parse_args()
    if args.first and not args.captures:
        parser.error("Captures required to record a first reading")
    for name in ["context-development","context-transfer"]:
        out = DATA / (name+"-scores.json")
        if args.first and name.endswith(args.first):
            rows = source_check(name)
            with out.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(dict(metrics=validate(name,rows),rows=rows), f,indent=2)
                f.write("\n")
        saved = read(name+"-scores")
        if args.captures and source_check(name) != saved["rows"]:
            raise ValueError("Model outputs changed")
        if args.captures:
            # One dated highlight was truncated at 9.30 on the first reading.
            # The complete condition is at 142:287. No ID or decision may drift.
            revised = [dict(r, spans=[[142, 287]]) if r["id"] == "new21-07" else r
                       for r in saved["rows"]]
            if source_check(name, preserve_times=True) != revised:
                raise ValueError("Unexpected change to a reviewed passage")
        if saved["metrics"] != validate(name, saved["rows"]):
            raise ValueError("Recorded totals changed")
        print(name, saved["metrics"]["descriptive"], [r["id"] for r in saved["metrics"]["errors"]])
    # Keep controls and third-party copies separate from operator-issued outages.
    labels = read("context-transfer")
    transfer = read("context-transfer-scores")["rows"]
    for group in sorted({(x["agency"], x["kind"]) for x in labels}):
        rows = [r for x,r in zip(labels,transfer,strict=True) if (x["agency"],x["kind"]) == group]
        print(*group, len(rows), report(rows)["context"])
    if args.captures:
        from tools.map_study import sources
        original = [row for group in sources() for row in group]
        previous = report(score(original))
        if (previous["cases"] != 249 or previous["context"]["correct"] != 211
                or previous["errors"]):
            raise ValueError("Known references changed")
    if warning_check.run(context_reader,list(warning_check.cases()))[0] != (48,0,0):
        raise ValueError("Warning contrast regression")
    counts = known()
    if args.first == "development":
        with (DATA / "context-known.json").open("x", encoding="utf-8", newline="\n") as f:
            json.dump(counts,f,indent=2)
            f.write("\n")
    if counts != read("context-known"):
        raise ValueError("Known scores changed")
    for area, group in counts.items():
        print(area, group["cases"], group["notice"], group["context"])


if __name__ == "__main__":
    main()
