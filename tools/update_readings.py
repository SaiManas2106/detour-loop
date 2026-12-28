"""Replay the first checks of the recommendations before and after changes in 2022."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import revision_audit as audit
import engine
import notice_reader

OUT = audit.DATA / "revision-readings.json"
METHODS = ("number", "desk", "notice")


def read(name):
    return json.loads((audit.DATA / (name + ".json")).read_bytes())


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def norm(text):
    return digest(" ".join(text.lower().split()))


def earlier():
    texts = set()
    for name in ("real-boston", "real-network", "real-recent", "real-whole", "advisories",
                 "holdout", "new_sample", "confirmation", "south-station"):
        obj = read(name)
        if isinstance(obj, dict):
            obj = obj["notices"]
        for item in obj:
            for row in item.get("rows", [item]):
                texts.add(norm(row.get("text") or row.get("header") or ""))
    return texts


def material(path):
    import duckdb
    if not path.is_file() or any(ch in str(path) for ch in "*?[]"):
        raise ValueError("Supply the local archive file.")
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != read("revision-census")["archive"]:
            raise ValueError("Different source snapshot")
    sql = audit.EXTRACT.partition("\nSELECT id, pub, withdrawn, lo, hi, lift,")[0]
    with duckdb.connect(":memory:", config=dict(autoload_known_extensions=False,
                                              autoinstall_known_extensions=False)) as db:
        raw = db.execute(sql + " SELECT id,pub,lift,head,body FROM revisions",
                         dict(file=str(path.resolve()), lo=audit.FIRST, hi=audit.STOP)).fetchall()
    return {(k, t, lift): b if b and b.strip() else h or "" for k, t, lift, h, b in raw}


def run(path, labels):
    inputs = material(path)
    known = earlier()
    weights = notice_reader.load()
    records = []
    for row in labels:
        key, t, lift = row["id"], row["at"], row["lift"]
        text = inputs[key, t, lift]
        if digest(text) != row["sha256"]:
            raise ValueError("Unexpected input text")
        predicted = notice_reader.predict(text, weights)["model"]
        numeric = set(re.findall(r"\belevators?\s*#?\s*(\d+)\b", text, re.I))
        english = {r["to"] for r in engine.instructions(dict(text=text, lift=lift))}
        records.append(dict(id=key, at=t, number=sorted(numeric-{lift}), desk=sorted(english-{lift}),
                            notice=sorted(set(predicted)-{lift}), normalized=norm(text), seen=norm(text) in known))
    return records


def metrics(pairs):
    tp = fp = fn = exact = 0
    for target, prediction in pairs:
        left, right = set(target), set(prediction)
        tp += len(left & right)
        fp += len(right - left)
        fn += len(left - right)
        exact += left == right
    return dict(correct=tp, extra=fp, missed=fn, exact=exact,
                precision=round(tp/(tp+fp),4) if tp+fp else None,
                recall=round(tp/(tp+fn),4) if tp+fn else None)


def measure(labels, predictions):
    cohort = read("revision-census")
    pairs = [(r["id"],r["prev"],r["pub"]) for r in audit.oracle(cohort["rows"])
             if r["wording"] and r["id"] not in cohort["prior"]]
    keys = {(k,t) for k,a,b in pairs for t in (a,b)}
    items = {}
    seen = set()
    distinct = []
    for row, result in zip(labels, predictions, strict=True):
        k, t = row["id"], row["at"]
        if (result["id"],result["at"]) != (k,t) or row["lift"] in row["expected"]:
            raise ValueError("Version alignment changed")
        items[k,t] = {**row, **result}
        if not result["seen"] and result["normalized"] not in seen:
            distinct.append(items[k,t])
        seen.add(result["normalized"])
    if keys != items.keys() or len(keys) != len(labels):
        raise ValueError("Missing or repeated version")
    def version_score(rows):
        return dict(n=len(rows), **{m:metrics((r["expected"],r[m]) for r in rows) for m in METHODS})
    movements = [(items[k,a],items[k,b]) for k,a,b in pairs]
    changed = [(x,y) for x,y in movements if x["expected"] != y["expected"]]
    def delta(rows):
        return dict(**version_score([b for a,b in rows]), copy_prior=metrics(
            (b["expected"],a["expected"]) for a,b in rows))
    # Show each changed link set with its own frozen output for inspection.
    examples = [dict(id=a["id"], lift=a["lift"], before=a["at"], after=b["at"],
                     prior=a["expected"], current=b["expected"], reader=b["notice"], desk=b["desk"])
                for a,b in changed]
    return dict(versions=version_score(items.values()), examples=examples, normalized_texts=len(seen),
                prior_text_count=sum(r["seen"] for r in items.values()), distinct_unmatched=version_score(distinct),
                transitions=delta(movements), changed=delta(changed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--first", action="store_true")
    args = parser.parse_args()
    if args.first and (not args.archive or OUT.exists()):
        parser.error("First reading requires an archive and an unused output path")
    labels = read("revision-labels")
    preds = run(args.archive, labels) if args.archive else read("revision-readings")["predictions"]
    metrics = measure(labels,preds)
    # Derive the new display from the original frozen predictions, leaving
    # the first aggregate intact.
    examples = metrics.pop("examples")
    obj = dict(labels=digest(json.dumps(labels,sort_keys=True)), metrics=metrics, predictions=preds)
    if args.first:
        OUT.write_text(json.dumps(obj,indent=2)+"\n", encoding="utf-8", newline="\n")
    if obj != read("revision-readings"):
        raise ValueError("First results changed")
    if read("revision-examples") != examples:
        raise ValueError("Illustrative change list does not match the recorded first predictions")
    m = obj["metrics"]
    print("Versions",m["versions"]["n"],"links",m["versions"]["notice"],"target changes",m["changed"]["n"])
