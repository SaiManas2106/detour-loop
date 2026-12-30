"""Replay a controlled copy error in historical notices, with unchanged controls."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import notice_demo
from tools import lamp_audit as lamp

RESULTS = lamp.LABELS.with_name("number-edits.json")
NUMBER = re.compile(r"(?<!\d)\d{3}(?!\d)")
ADDRESS = {568332, 574236}


def references():
    return [r for r in json.loads(lamp.LABELS.read_bytes()) if r["expected"]]


def variants(label, first):
    yield None, "original"
    for unit in label["expected"]:
        if unit != first:
            yield unit, "address" if label["id"] in ADDRESS else "lift"


def trials(label, text):
    if lamp.lamp.digest(text) != label["digest"]:
        raise ValueError("Check original alert text")
    heading = text.split("\n", 1)[0]
    first = NUMBER.search(heading).group()
    kind = r"101 Arch St" if label["id"] in ADDRESS else r"Elevator " + first
    if not re.search(kind, heading, re.I):
        raise ValueError("Check the role of the heading number")
    for old, category in variants(label, first):
        draft = text
        if old is not None:
            match = next(m for m in NUMBER.finditer(text) if m.group() == old)
            draft = text[:match.start()] + first + text[match.end():]
        # Check the proposed digits only. A copy can pass a membership check
        # without preserving the role in which the number appeared.
        unseen = sorted(set(NUMBER.findall(draft)) - set(NUMBER.findall(text)))
        result = notice_demo.inspect(text, draft)["prose"]
        yield dict(id=label["id"], was=old, number=first, kind=category,
                   new_digits=unseen, status=result["status"], blocked=result["blocked"],
                   disputed=result["disputed"])


def replay(folder):
    archive = json.loads((folder / "lamp-wording.json").read_bytes())
    texts = {r["id"]: r["text"] for r in archive}
    if len(archive) != len(texts) or len(texts) != 151:
        raise ValueError("Check input archive")
    return [row for label in references() for row in trials(label, texts[label["id"]])]


def summarize(rows):
    by_id = {}
    seen = []
    counts = Counter()
    for r in rows:
        first = by_id.setdefault(r["id"], r["number"])
        if first != r["number"] or not NUMBER.fullmatch(first) or r["new_digits"]:
            raise ValueError("Unexpected heading or membership check")
        seen.append((r["id"], r["was"], r["kind"]))
        if r["status"] == "hold" and r["blocked"] == r["disputed"] == [first]:
            action = "conflict" if r["kind"] == "original" else "blocked"
        elif not r["blocked"] and not r["disputed"] and r["status"] in ("same", "changed"):
            action = r["status"]
        else:
            raise ValueError("Check observed draft status")
        counts[r["kind"] + "_" + action] += 1
    expected = [(s["id"], n, k) for s in references() for n, k in variants(s, by_id.get(s["id"]))]
    if seen != expected or counts != dict(original_same=85, original_conflict=1,
                                          lift_blocked=117, address_changed=6):
        raise ValueError("Check every control, substitution and status")
    return dict(counts)


def demo():
    rows = json.loads(RESULTS.read_bytes())
    totals = summarize(rows)
    examples = []
    for alert, old in [(332957, "719"), (568332, "804"), (1047709, None), (332957, None)]:
        row = next(r for r in rows if r["id"] == alert and r["was"] == old)
        examples.append(row)
    if [r["number"] for r in examples] != ["716", "101", "858", "716"]:
        raise ValueError("Check featured records")
    return dict(totals=totals, cases=examples)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--captures", type=Path)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    if args.record and not args.captures:
        cli.error("Supply original passages")
    if args.captures:
        observed = replay(args.captures)
        if args.record:
            with RESULTS.open("x", encoding="utf-8", newline="\n") as f:
                f.write("[\n" + ",\n".join(json.dumps(r, separators=(",", ":")) for r in observed) + "\n]\n")
        if observed != json.loads(RESULTS.read_bytes()):
            raise ValueError("Recorded edit decisions changed")
    print("Controlled copy exercise", demo()["totals"])
