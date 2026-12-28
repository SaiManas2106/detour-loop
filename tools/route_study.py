"""Read the structured route holdouts independently of the prose study."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import re

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.grounded_study import THIRTEENTH, DATA, extract, first, parity
from language import RX
import route_steps as route
import local_reader as local

EARLY = (ROOT / "tools/fourteenth_language.json").read_bytes().replace(b"\r\n", b"\n")
if hashlib.sha256(EARLY).hexdigest() != "3a345d6208fdd9213e37d297dbc2b7e9a17a511107d186a1933b084a3830d4f0":
    raise ValueError("Check prior step grammar")
FOURTEENTH = {k: re.compile(v, re.I) for k, v in json.loads(EARLY).items()}
NEW = {
    "remaining": ("fd0d551cfd457b8d31ddebdba5bf89ec447bb869aaa4b636264845f6b1a98e68",
                  "8e6026e19914c69be28dbe621ed4c5076d08cce89e51cef4a557917f76b6b7b4"),
}
LOCKS = {
    "metro": ("5d4e3c62c4dce871bb38baf07585ea3482eb957a0dc113d280f05e72b23bd1ed",
              "06376f65c094ec18c04e6fcc0d0a0b8f38c3dc0590d51d977a500925a165d1bc"),
    "osaka": ("57330903560e70396c86cb58b2c4984fc0c8ce578c811bd27b268b0cf4072c79",
              "f83b58d16ba42f872207ae6c11e3d46480ae6236a57b8bad04a6c1592ba67840"),
}
METHODS = ("baseline", "rules", "model", "combined")


def prompt(revised):
    return first.sha(json.dumps([route.thread("", revised), route.focused.SCHEMA], sort_keys=True))


def source(group):
    digest, protocol = {**LOCKS, **NEW}[group]
    folder = first.INPUT / group
    if hashlib.sha256((folder / "protocol.json").read_bytes()).hexdigest() != protocol:
        raise ValueError("Check original source log")
    # Keep punctuation and letter case in distinct route steps.
    docs = [json.loads((folder / (name + ".json")).read_bytes()) for name in ("rows", "blind", "second")]
    rows, blind, labels = docs
    if (hashlib.sha256((folder / "rows.json").read_bytes()).hexdigest() != digest
            or [{k: r[k] for k in ("id", "agency", "station", "url", "text")} for r in rows] != blind
            or len(labels) != len(rows) or len({r["text"] for r in rows}) != len(rows)):
        raise ValueError("Check source material")
    # Normalize case only, as in the passenger reader. Two literal "d"
    # annotations on the additional lines differ only by case.
    second = {r["id"]: sorted(k.upper() for k in r["expected"]) for r in labels}
    if any(second[r["id"]] != sorted(r["expected"]) for r in rows):
        raise ValueError("Resolve labels before inference")
    return rows


def record(row, votes, revised):
    text = row["text"]
    if [list(span) for span, _ in route.questions(text, revised)] != [v[:3] for v in votes]:
        raise ValueError("Unexpected candidate")
    steps = route.exact_steps(text, revised)
    rules, _ = extract(text, RX if revised else FOURTEENTH)
    return dict(id=row["id"], station=row["station"], url=row["url"], sha256=first.sha(text),
                sequence=first.sha("\n".join(text.splitlines()[2:])),
                prompts=[first.sha(q) for _, q in route.questions(text, revised)], votes=votes, steps=steps,
                expected=sorted(row["expected"]), baseline=extract(text, FOURTEENTH if revised else THIRTEENTH)[0], rules=rules,
                **route.compare(rules, steps, votes))


def results(rows):
    by_steps = {}
    calls = {}
    for r in rows:
        by_steps.setdefault(r["sequence"], r)
        for key, vote in zip(r["prompts"], r["votes"], strict=True):
            if vote[3] not in ("USE", "OTHER", "FAILED") or calls.setdefault(key, vote[3:]) != vote[3:]:
                raise ValueError("Inconsistent local decision")
    return dict(all=first.summarize(rows, METHODS),
                unique_steps=first.summarize(list(by_steps.values()), METHODS),
                candidates=sum(len(r["votes"]) for r in rows),
                calls=len(calls), failures=sum(v[0] == "FAILED" for v in calls.values()))


def capture(group, path, revised):
    if path.exists():
        raise ValueError("First results already exist")
    source_rows = source(group)
    runtime = local.identity()
    runtime["prompt_sha256"] = prompt(revised)
    cache, rows = {}, []
    for row in source_rows:
        rows.append(record(row, route.infer(row["text"], cache, revised), revised))
    report = dict(inputs=list({**LOCKS, **NEW}[group]), runtime=runtime, scores=results(rows), details=rows)
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2)
        f.write("\n")


def verify(group, report, inputs=False, revised=False):
    rows = report["details"]
    if (report["inputs"] != list({**LOCKS, **NEW}[group]) or report["runtime"]["digest"] != local.DIGEST
            or report["runtime"]["prompt_sha256"] != prompt(revised) or report["runtime"]["options"] != local.OPTIONS
            or report["scores"] != results(rows) or len({r["id"] for r in rows}) != len(rows)):
        raise ValueError("Check route predictions")
    for r in rows:
        expected = route.compare(r["rules"], r["steps"], r["votes"])
        if any(r[k] != v for k, v in expected.items()):
            raise ValueError("Changed model additions")
    if inputs:
        checks = []
        for original, row in zip(source(group), rows, strict=True):
            if record(original, row["votes"], revised) != row:
                raise ValueError("Changed route or result")
            checks.append([original["text"], extract(original["text"], RX if revised else FOURTEENTH)[1]])
        parity(checks, None if revised else json.loads(EARLY))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", choices={**LOCKS, **NEW})
    parser.add_argument("--revised", action="store_true")
    parser.add_argument("--inputs", action="store_true")
    args = parser.parse_args()
    seen = set()
    groups = {**LOCKS, **NEW}
    for group in [args.capture] if args.capture else groups:
        name = "route" if args.revised else "steps"
        path = (first.INPUT if args.capture else DATA) / f"{name}-{group}.json"
        if args.capture:
            capture(group, path, args.revised)
        report = json.loads(path.read_bytes())
        verify(group, report, args.inputs, args.revised)
        for r in report["details"]:
            if r["sha256"] in seen:
                raise ValueError("Repeated route")
            seen.add(r["sha256"])
        s = report["scores"]
        print(group, s["all"]["cases"], "routes", s["candidates"], "candidates", s["calls"], "calls")
        for key, score in s["all"]["metrics"].items():
            print(key, score["tp"], "correct", score["fp"], "extra", score["fn"], "missed", score["lost"])
    print("Verified", len(seen), "distinct route passages")
