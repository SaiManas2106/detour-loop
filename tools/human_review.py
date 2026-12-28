"""Build a blind offline review or compare two independently collected response files."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "detour-blind-1"
MAX_BYTES = 65536


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def packet(whole=False):
    files = ("real-whole.json",) if whole else ("real-boston.json", "real-recent.json")
    total = 57 if whole else 215
    cases = []
    for name in files:
        for row in json.loads((ROOT / "data" / name).read_bytes()):
            if (row["lift"] is None) != whole:
                raise ValueError("Unexpected source lift visibility.")
            day = datetime.fromtimestamp(row["created"], timezone.utc).date()
            cases.append(dict(id=row["id"], date=str(day), source=row["lift"], text=row["text"]))
    if len(cases) != total or len({c["id"] for c in cases}) != total:
        raise ValueError(f"Expected {total} distinct notice IDs.")
    cases.sort(key=lambda c: digest([SCHEMA, c["id"]]))
    return dict(schema=SCHEMA, batch=digest(cases), cases=cases)


def render(data):
    template = (ROOT / "web" / "label.html").read_text(encoding="utf-8")
    if template.count("__PACKET__") != 1:
        raise ValueError("Invalid review template.")
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    return template.replace("__PACKET__", payload)


def build():
    for whole, name in ((False, "Blind-review.html"), (True, "Blind-whole.html")):
        target = ROOT / "artifacts" / name
        target.parent.mkdir(exist_ok=True)
        target.write_text(render(packet(whole)), encoding="utf-8", newline="\n")
    print("Built separate blind forms for 215 directions and 57 whole notices. No human responses collected.")


def read_file(path):
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Response file exceeds 64 KiB.")
    obj = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(obj, dict):
        raise ValueError("Expected a JSON object.")
    return obj


def answers(rows, sources):
    if not isinstance(rows, list) or len(rows) > len(sources):
        raise ValueError("Invalid number of responses.")
    result = {}
    for row in rows:
        if not isinstance(row, list) or len(row) != 2:
            raise ValueError("Expected [notice ID, response] pairs.")
        key, value = row
        if not isinstance(key, str) or key not in sources or key in result:
            raise ValueError("Unknown or repeated notice ID.")
        if value is not None:
            if (not isinstance(value, list) or len(value) > 16 or
                    any(not isinstance(s, str) or not re.fullmatch("[0-9]{1,5}", s)
                        or s == sources[key] for s in value) or len(set(value)) != len(value)):
                raise ValueError(f"Invalid other-lift IDs for notice {key}.")
            value = sorted(value)
        result[key] = value
    return result


def load_review(path, data, sources):
    obj = read_file(path)
    if (set(obj) != {"schema", "batch", "answers"} or
            obj["schema"] != data["schema"] or obj["batch"] != data["batch"]):
        raise ValueError("Use exports from the selected review packet. Use --whole for full notices.")
    return answers(obj["answers"], sources)


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def score(cases, consensus, *, prior=False):
    # Keep reader logic out of both the build and initial comparison.
    sys.path.insert(0, str(ROOT))
    from language import references
    from tools.language_eval import THIRD
    tp = fp = fn = exact = 0
    for case in cases:
        if case["id"] not in consensus:
            continue
        source = case["source"] or ""
        refs = (references(case["text"], source, False, THIRD) if prior
                else references(case["text"], source))
        predicted = {r["to"] for r in refs} - {source}
        target = set(consensus[case["id"]])
        exact += predicted == target
        tp += len(predicted & target)
        fp += len(predicted - target)
        fn += len(target - predicted)
    return dict(scored=len(consensus), exact=exact, tp=tp, fp=fp, fn=fn,
                precision=ratio(tp, tp + fp), recall=ratio(tp, tp + fn))


def pilot(path, *, whole=False):
    """Score only a completed single-person exercise. Always report uncertain answers."""
    data = packet(whole)
    sources = {c["id"]: c["source"] for c in data["cases"]}
    responses = load_review(path, data, sources)
    if responses.keys() != sources.keys():
        raise ValueError("Finish the packet before seeing scores. Use Unsure where needed.")
    decided = {k: v for k, v in responses.items() if v is not None}
    return dict(study="Single reviewer pilot only", batch=data["batch"], total=len(sources),
                unsure=len(sources)-len(decided), coverage=ratio(len(decided), len(sources)),
                previous_resolved_only=score(data["cases"], decided, prior=True),
                reader_resolved_only=score(data["cases"], decided))


def compare(left, right, *, whole=False, worksheet=False, adjudication=None):
    if left.samefile(right):
        raise ValueError("Two separate review files are required.")
    data = packet(whole)
    sources = {c["id"]: c["source"] for c in data["cases"]}
    a, b = [load_review(p, data, sources) for p in (left, right)]
    pair = digest([data["batch"], a, b])
    agreed, pending, missing, different = {}, {}, [], []
    for key, source in sources.items():
        if key not in a or key not in b:
            missing.append(key)
        elif a[key] is not None and b[key] is not None and a[key] == b[key]:
            agreed[key] = a[key]
        else:
            pending[key] = source
            if a[key] is not None and b[key] is not None:
                different.append(key)
    if worksheet:
        return dict(pair=pair, confirmed=False, decisions=[[k, None] for k in pending])
    n = len(agreed) + len(different)
    report = dict(total=len(sources), omitted_a=[k for k in sources if k not in a],
                  omitted_b=[k for k in sources if k not in b], missing_either=missing,
                  unsure_a=[k for k in a if a[k] is None], unsure_b=[k for k in b if b[k] is None],
                  both_definite=n, agreed=len(agreed), agreement=ratio(len(agreed), n),
                  disagree=different)
    consensus = agreed.copy()
    if adjudication is not None:
        form = read_file(adjudication)
        if (set(form) != {"pair", "confirmed", "decisions"} or form["pair"] != pair
                or form["confirmed"] is not True):
            raise ValueError("Confirm the worksheet for this exact review pair before scoring.")
        decisions = answers(form["decisions"], pending)
        if decisions.keys() != pending.keys():
            raise ValueError("Keep every pending row, using null for unresolved decisions.")
        consensus.update({k: v for k, v in decisions.items() if v is not None})
        report["adjudicated"] = len(consensus) - len(agreed)
        report["previous_resolved_only"] = score(data["cases"], consensus, prior=True)
        report["reader_resolved_only"] = score(data["cases"], consensus)
    report["unresolved"] = [k for k in sources if k not in consensus]
    report["needs_review"] = [dict(row, a=a[row["id"]], b=b[row["id"]]) for row in data["cases"]
                              if row["id"] in pending and row["id"] not in consensus]
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("build")
    solo = commands.add_parser("pilot", help="Single-person development exercise only")
    solo.add_argument("export", type=Path)
    solo.add_argument("--whole", action="store_true")
    check = commands.add_parser("compare")
    check.add_argument("left", type=Path)
    check.add_argument("right", type=Path)
    check.add_argument("--whole", action="store_true", help="Compare 57 full notices with source IDs withheld.")
    mode = check.add_mutually_exclusive_group()
    mode.add_argument("--worksheet", action="store_true")
    mode.add_argument("--adjudication", type=Path)
    args = cli.parse_args()
    try:
        if args.command == "build":
            build()
        elif args.command == "pilot":
            print(json.dumps(pilot(args.export, whole=args.whole), indent=2))
        else:
            result = compare(args.left, args.right, whole=args.whole, worksheet=args.worksheet,
                             adjudication=args.adjudication)
            print(json.dumps(result, indent=2))
    except (OSError, ValueError, RecursionError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
