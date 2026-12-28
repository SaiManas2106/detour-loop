"""Classify directional and schedule language while retaining literal range spans."""
import json
from pathlib import Path
import re

from language import canonical
from outage_mentions import Mention, _SPLIT
import mention_model as mm
import structured_reader as sr

WEIGHTS = Path(__file__).resolve().parent / "data/group-weights.json"

# A singular "take lift 4 to 7" can describe a destination. Require a
# plural equipment noun or plural number marker and rule out units.
_RANGE = re.compile(
    r"\b(?:(?:lifts|elevators|elevs)\s+(?:(?:nos?\.?|numbers?)\s*)?|"
    r"(?:lift|elevator|elev)\s+(?:nos\.?|numbers)\s*)"
    r"#?(\d{1,5}[ \t]*(?:[-–—]|\bto\b|\bthrough\b)[ \t]*\d{1,5})\b"
    r"(?!\s*(?:[:/]|am\b|pm\b|mins?\b|hours?\b|minutes?\b|days?\b|floors?\b|levels?\b|"
    r"metres?\b|stops?\b|people\b|passengers?\b|weeks?\b|seconds?\b))", re.I)


def contextualize(text):
    base = list(sr.contextualize(text))
    ranges = list(_RANGE.finditer(text))
    for m in base:
        if not any(a < match.end() and b > match.start(1)
                   for _, a, b in m.codes for match in ranges):
            yield m
    for match in ranges:
        a, b = match.span(1)
        # Retain the column label or named field when the earlier reader
        # detected only the first endpoint.
        prior = next((m for m in base if m.codes[0][1] == a), None)
        left = prior.left if prior else _SPLIT.split(text[:match.start()])[-1].strip()
        right = _SPLIT.split(text[b:], maxsplit=1)[0].strip()
        yield Mention(((canonical(match[1]), a, b),), left[-350:], right[:350], "", "", "direct")


def predict(text, weights):
    scores, evidence = {}, {}
    for m in contextualize(text):
        p = round(mm.prob(sum(weights.get(k, 0) * v for k, v in mm.features(m).items())), 8)
        for code, a, b in m.codes:
            if code not in scores or p > scores[code]:
                scores[code], evidence[code] = p, [a, b]
    return dict(model=sorted(k for k, p in scores.items() if p >= mm.THRESHOLD),
                scores=scores, evidence=evidence)


def load():
    saved = json.loads(WEIGHTS.read_bytes())
    if saved["threshold"] != mm.THRESHOLD:
        raise ValueError("Check group reader version")
    return saved["weights"]
