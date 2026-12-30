"""Build the separate offline location exercise or privately score completions."""
import argparse
from collections import Counter
import getpass
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import assistance_review as reader
from tools import where_lift

# Each reader sees one case per task in each condition. Keep IDs and key out of the page.
PAIRS = (
    ("Use the lift by the information desk.", "Take the lift by the escalators.", "C"),
    ("Take the lift at the upper end of the hall.", "Use the lift at the upper end of the hall.", "S"),
    ("Use the elevator near the bus stop to reach the concourse.", "Take the elevator to reach the concourse.", "M"),
    ("Take the outbound elevator to reach the lobby.", "Use the inbound elevator to reach the lobby.", "C"),
    ("Use the lift by the ticket office.", "Please take the elevator beside the ticket office.", "S"),
    ("Take the lift by the car park.", "Please use the lift.", "M"),
)
OUTPUT = ROOT / "artifacts" / "Location-review.html"


def marked(text, weights):
    points = reader.predict(text, weights).get("access_points", [])
    return dict(text=text, spans=[p["place"] for p in points])


def items():
    weights = reader.load()
    return [[marked(a, weights), marked(b, weights)] for a, b, _ in PAIRS]


def page():
    data = items()
    if any(len(set(t["text"] for t in pair)) != 2 for pair in data):
        raise ValueError("A pair needs two distinct sentences")
    if any(t["text"] in row for pair in data for t in pair for row in where_lift.CASES):
        raise ValueError("Keep the demonstration separate")
    template = (ROOT / "web" / "location-review.html").read_text(encoding="utf-8")
    return template.replace("__ITEMS__", json.dumps(data, ensure_ascii=False).replace("<", r"\u003c"))


def digit(arm, answers):
    return (int(arm == "B") + sum(i * ("CMSU".index(c) + 1)
            for i, c in enumerate(answers, 1))) % 10


def evaluate(code):
    match = re.fullmatch(r"LP1-([AB])-([CMSU]{6})-(\d)", code.strip().upper(), re.ASCII)
    if not match or digit(*match.groups()[:2]) != int(match[3]):
        raise ValueError("Incomplete or mistyped location response")
    arm, answers, _ = match.groups()
    decisions = []
    totals = {"plain": Counter(), "highlight": Counter()}
    for i, ((_, _, key), answer) in enumerate(zip(PAIRS, answers, strict=True)):
        display = "highlight" if i % 2 == int(arm == "B") else "plain"
        decisions.append((display, answer == key))
        tally = totals[display]
        tally["decisions"] += 1
        tally["exact"] += int(answer == key)
        tally["unsure"] += int(answer == "U")
        tally["missed_problem"] += int(key != "S" and answer == "S")
        tally["extra_correction"] += int(key == "S" and answer in "CM")
        tally["wrong_problem"] += int(key != "S" and answer in "CM" and key != answer)
    return arm, {k: dict(v) for k, v in totals.items()}, decisions


def score(code):
    return evaluate(code)[1]


def panel(codes):
    """Summarize people, not six independent samples per person. Never emit their codes."""
    orders = Counter(A=0, B=0)
    totals = {"plain": Counter(), "highlight": Counter()}
    differences = Counter(better=0, tied=0, worse=0, sum_exact_change=0, sum_missed_change=0)
    by_pair = [{k: Counter(decisions=0, exact=0) for k in totals} for _ in PAIRS]
    for code in codes:
        arm, scores, decisions = evaluate(code)
        orders[arm] += 1
        for key in totals:
            totals[key].update(scores[key])
        delta = scores["highlight"]["exact"] - scores["plain"]["exact"]
        differences["better" if delta > 0 else "worse" if delta < 0 else "tied"] += 1
        differences["sum_exact_change"] += delta
        differences["sum_missed_change"] += scores["highlight"]["missed_problem"] - scores["plain"]["missed_problem"]
        for pair, (display, exact) in zip(by_pair, decisions, strict=True):
            pair[display].update(decisions=1, exact=int(exact))
    if not sum(orders.values()):
        raise ValueError("No complete location responses")
    return dict(people=sum(orders.values()), orders=orders, both_orders=all(orders.values()),
                balanced=orders["A"] == orders["B"], decisions=totals, paired=differences,
                pairs=by_pair if all(orders.values()) else None)


def private_codes():
    while True:
        value = getpass.getpass("Next private location code (hidden, blank to finish) ").strip()
        if not value:
            return
        yield value


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--panel", action="store_true", help="Summarize eligible people privately")
    mode.add_argument("--score", action="store_true", help="Enter one code privately at a terminal")
    args = cli.parse_args()
    if args.score or args.panel:
        if not sys.stdin.isatty():
            cli.error("Use a private interactive terminal")
        try:
            result = panel(private_codes()) if args.panel else score(getpass.getpass("Private location code (hidden) "))
            print(json.dumps(result, indent=2))
        except ValueError as exc:
            cli.error(str(exc))
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(page(), encoding="utf-8", newline="\n")
        print("Created Location-review.html for an offline comparison.")
