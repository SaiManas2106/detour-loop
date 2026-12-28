"""Score original passenger directions without redistributing the source material."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import local_reader as local
from tools.language_eval import metrics
from tools.agency_eval import interval
from tools.operator_check import extract, parity
from tools.canada import ELEVENTH, RULES_11

INPUT = ROOT / "artifacts/operator9"
REPORT = ROOT / "data/local-first.json"
LOCK = {
    "rail": "44b5dc60df63ada12b5e7a0910512cee950f7744e1c325aaf63438d5f67cbd6c",
    "hk": "ccc40be4d2fed41a0d6e31cace5264e0e03953ff1160d4697af63a2c141b6270",
    "na": "5c13657118db2dcb6bfdc743c9bba2b5cd8b23fa321eebbc85ecefdc238c5e45",
}


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def summarize(rows, methods=("baseline", "model", "combined")):
    out = dict(cases=len(rows), positive_cases=sum(bool(r["expected"]) for r in rows),
               failures=sum(r["failure"] for r in rows), metrics={})
    for key in methods:
        scores = metrics(rows, key)
        if key == "model":
            # A failed call on a negative control is not a successful reading.
            scores["valid_exact"] = sum(not r["failure"] and set(r[key]) == set(r["expected"]) for r in rows)
        for rate, error in (("precision", "fp"), ("recall", "fn")):
            scores[rate + "_interval"] = interval(scores["tp"], scores["tp"] + scores[error])
        for diff, first, second in (("lost", "baseline", key), ("gained", key, "baseline")):
            wrong = {r["id"]: sorted(set(r["expected"]) & set(r[first]) - set(r[second])) for r in rows}
            scores[diff] = {k: v for k, v in wrong.items() if v}
        scores["target_on_sample"] = (scores["tp"] > 0 and
            scores["tp"] * 100 >= 95 * (scores["tp"] + scores["fp"]) and
            not scores["lost"])
        out["metrics"][key] = scores
    return out


def load(locks=LOCK, alternate=None):
    groups = []
    seen = set()
    for folder, digest in locks.items():
        path = INPUT / folder
        raw = (path / "rows.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"{folder} primary reading changed")
        rows = json.loads(raw)
        blind = json.loads((path / "blind.json").read_bytes())
        labels = json.loads((path / "second.json").read_bytes())
        second = {r["id"]: sorted(r["expected"]) for r in labels}
        if (len(labels) != len(rows) or len(second) != len(rows) or
                [{k: r[k] for k in ("id", "agency", "station", "url", "text")} for r in rows] != blind):
            raise ValueError("Check blind copy")
        for r in rows:
            key = re.sub(r"\W", "", r["text"].casefold())
            other = (alternate or {}).get(r["id"], sorted(r["expected"]))
            if not key or key in seen or other != second[r["id"]]:
                raise ValueError("Resolve duplicates or conflicting labels before inference")
            seen.add(key)
            groups.append(r)
    return groups


def groups(rows):
    by_operator = defaultdict(list)
    for row in rows:
        by_operator[row["agency"]].append(row)
    return {k: summarize(v) for k, v in sorted(by_operator.items())}


def public_copy(report):
    """Retain every false ID as one distinct opaque token per row.

    Small models can emit arbitrary pieces of the source such as phone
    numbers. Keep only the identities used in the other scored columns.
    """
    clean = []
    for r in report["details"]:
        safe = set(r["expected"] + r["combined"] + r["baseline"])
        ids = sorted(code if code in safe else f"UNSUPPORTED{i}"
                     for i, code in enumerate(r["model"], 1))
        clean.append(dict(r, model=ids))
    public = dict(report, details=clean, groups=groups(clean), overall=summarize(clean))
    for k in ("baseline", "model", "combined"):
        for field in ("tp", "fp", "fn", "exact", "precision", "recall", "false_alerts"):
            if public["overall"]["metrics"][k][field] != report["overall"]["metrics"][k][field]:
                raise ValueError("Redaction changed scores")
    return public


def verify(report):
    rows = report["details"]
    if (report["inputs"] != LOCK or report["runtime"]["digest"] != local.DIGEST
            or report["runtime"]["prompt_sha256"] != sha(local.SYSTEM)
            or len({r["sha256"] for r in rows}) != len(rows)
            or len({r["id"] for r in rows}) != len(rows)):
        raise ValueError("Check model, duplicate or source commitment")
    for r in rows:
        added = set(r["additions"])
        if not (set(r["combined"]) == set(r["baseline"]) | added
                and added <= set(r["model"]) and not added & set(r["baseline"])):
            raise ValueError("Unexplained changed link")
        url = urlsplit(r["url"])
        if url.scheme != "https" or url.username or url.query:
            raise ValueError("Expected a direct public source")
        for key in ("model", "baseline", "combined", "expected"):
            if not all(re.fullmatch(r"[A-Z0-9-]{1,21}", code) for code in r[key]):
                raise ValueError("Unsupported code in public output")
    if report["groups"] != groups(rows) or report["overall"] != summarize(rows):
        raise ValueError("Metrics differ")


def run():
    rows = load()
    runtime = local.identity()
    details = []
    spans = []
    for i, row in enumerate(rows, 1):
        text = row["text"]
        failure = False
        try:
            ids, elapsed = local.infer(text)
        except local.LocalError:
            ids, elapsed, failure = [], None, True
        result = local.compare(text, ids, ELEVENTH)
        _, evidence = extract(text, ELEVENTH)
        spans.append([text, evidence])
        details.append(dict(id=f"notice-{i:03d}", agency=row["agency"], station=row["station"],
                            url=row["url"], sha256=sha(text), expected=sorted(row["expected"]),
                            failure=failure, ms=elapsed, **result))
    parity(spans, RULES_11)
    return dict(runtime=runtime, inputs=LOCK, groups=groups(details), overall=summarize(details),
                details=details)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true", help="Private local inference on retained sources")
    parser.add_argument("--inputs", action="store_true", help="Check all original labels and source spans")
    args = parser.parse_args()
    if args.capture:
        path = INPUT / "local-first.json"
        if path.exists():
            raise ValueError("First results already recorded")
        report = public_copy(run())
        with path.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, indent=2)
            f.write("\n")
    else:
        report = json.loads(REPORT.read_bytes())
    verify(report)
    if args.inputs:
        for original, r in zip(load(), report["details"], strict=True):
            if (r["sha256"] != sha(original["text"]) or sorted(original["expected"]) != r["expected"]
                    or not all(original[k] == r[k] for k in ("agency", "url", "station")) or
                    any(r[k] != v for k, v in local.compare(original["text"], r["model"], ELEVENTH).items())):
                raise ValueError("Source or decision differs")
    for k, m in report["overall"]["metrics"].items():
        print(k, m["tp"], "correct", m["fp"], "extra", m["fn"], "missed", m["lost"])
    print("Verified", len(report["details"]), "passages with", report["overall"]["failures"], "failures")


if __name__ == "__main__":
    main()
