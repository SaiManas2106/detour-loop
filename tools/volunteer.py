"""Summarize private DL1 feedback from six historical notices. Counts only."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
# Position, public notice ID and checkbox order on the DL1 form.
ITEMS = (
    (17, "514165", ("994", "995")),
    (0, "481163", ("965",)),
    (50, "670697", ("1", "748", "749")),
    (49, "670600", ("2", "782")),
    (45, "651832", ("744", "745", "800")),
    (52, "674614", ("52", "128")),
)


def decode(code):
    match = re.fullmatch(r"DL1-([0-7?]{6})-([0-9])", code)
    if not match:
        raise ValueError("Invalid DL1 format.")
    values, check = match.groups()
    total = sum(i * (9 if c == "?" else int(c)) for i, c in enumerate(values, 1))
    if total % 10 != int(check):
        raise ValueError("Incorrect check digit.")
    answers = []
    for c, (_, _, options) in zip(values, ITEMS):
        if c == "?":
            answers.append(None)
            continue
        mask = int(c)
        if mask >= 1 << len(options):
            raise ValueError("Choice outside the available options.")
        answers.append(tuple(opt for bit, opt in enumerate(options) if mask & (1 << bit)))
    return tuple(answers)


def submissions(path):
    counts = Counter()
    with path.open(encoding="utf-8-sig") as file:
        for line_no, line in enumerate(file, 1):
            try:
                counts[decode(line.removesuffix("\n"))] += 1
            except ValueError as exc:
                raise ValueError(f"Line {line_no}. {exc}") from None
    if not counts:
        raise ValueError("The response file is empty.")
    return counts


def reader_counts(agreed):
    if __package__ in (None, ""):
        sys.path.insert(0, str(ROOT))
    from tools.human_review import score

    records = json.loads((ROOT / "data" / "real-whole.json").read_bytes())
    cases = []
    for index, key, _ in ITEMS:
        if index >= len(records) or records[index]["id"] != key:
            raise ValueError("The source notices no longer match DL1.")
        if key in agreed:
            cases.append(dict(id=key, text=records[index]["text"], source=""))
    return dict(items=len(agreed), previous_exact=score(cases, agreed, prior=True)["exact"],
                current_exact=score(cases, agreed)["exact"])


def summarize(path, *, count_repeats=False):
    counts = submissions(path)
    submitted = sum(counts.values())
    participants = submitted if count_repeats else len(counts)
    repeats = submitted - len(counts)
    items = []
    agreed = {}
    definite = eligible = 0
    for i, (_, key, _) in enumerate(ITEMS):
        votes = Counter()
        for answers, copies in counts.items():
            votes[answers[i]] += copies if count_repeats else 1
        definite += participants - votes[None]
        if participants >= 2 and None not in votes:
            eligible += 1
            if len(votes) == 1:
                agreed[key] = next(iter(votes))
        distribution = {"unsure" if v is None else ", ".join(v) or "none": n
                        for v, n in votes.items()}
        items.append(dict(item=i + 1, notice=key, counts=dict(sorted(distribution.items()))))
    return dict(
        scope="Private pilot counts only. Codes cannot establish independent participation.",
        submissions=submitted, participants_counted=participants, repeated_codes=repeats,
        repeats_counted=count_repeats,
        coverage=dict(definite_answers=definite, total_answers=participants * len(ITEMS)),
        unanimous_exact=dict(agreed=len(agreed), all_definite_with_two_or_more=eligible,
                             total_items=len(ITEMS)),
        items=items, readers_on_unanimous_items=reader_counts(agreed) if agreed else None,
    )


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", type=Path, help="Private UTF-8 file with one code per line.")
    cli.add_argument("--count-repeats", action="store_true",
                     help="Only when each repeat is confirmed to come from a different volunteer.")
    args = cli.parse_args(argv)
    try:
        report = summarize(args.file, count_repeats=args.count_repeats)
    except (OSError, UnicodeError):
        cli.error("Could not read the file. Check access and UTF-8 encoding.")
    except ValueError as exc:
        cli.error(str(exc))
    if report["repeated_codes"]:
        action = "included" if args.count_repeats else "excluded"
        print(f"Warning: identical codes {action} after the first occurrence. "
              "Different people can give identical answers. Verify participants separately.",
              file=sys.stderr)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
