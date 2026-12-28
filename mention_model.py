"""Learn independent recommendation scores for local mentions."""
from collections import Counter
import json
from pathlib import Path
import random
import re
import math

from language import canonical
from lift_classifier import prob, tokens, training_rows, LEXICON
from outage_mentions import mentions
from role_examples import exercises

WEIGHTS = Path(__file__).resolve().parent / "data/mention-weights.json"
THRESHOLD = .5
# Context features. Neither a word nor a pattern fixes a decision. A
# sentence can activate multiple conflicting features with learned weights.
PATTERNS = {
    "descriptive": r"\b(?:served|serviced|provided) by\b",
    "ride": r"\b(?:use|using|used|utili[sz]e|utili[sz]ing|take|taking|via|board|ride|choose)\b",
    "travel": r"\b(?:head|go|proceed|travel|cross|walk|follow|redirect|direct(?:ed|ing)?|routed?|enter|detour)\b",
    "choice": r"\b(?:alternat(?:es?|ives?|ively)|options?|recommend\w*|substitute|instead|other|detour|another|diversion)\b",
    "request": r"\b(?:please|must|can|should|advised|permitted|directed|encouraged|asked|may)\b",
    "location": r"\b(?:near|adjacent|next|beside|opposite|alongside|past|under|behind|beyond|following)\b",
    "forbidden": r"\b(?:no|never|cannot|not|avoid|except|bypass|without|instead of|rather than|don.t|restricted|staff only)\b",
    "offline": r"\b(?:out (?:of |for )|down|clos\w+|unavailable|fault\w*|suspend\w*|broken|outage|off.?line|inoperative|non.operational|not available|shut\w*|interrupt\w*|inaccessible)\b",
    "repair": r"\b(?:maintenan\w*|repair\w*|refurbish\w*|work|project|moderni\w+|renov\w+|inspect\w*|replac\w*|upgrade\w*)\b",
    "condition": r"\b(?:when|once|after|if|unless|should .{0,30} fail)\b",
    "return": r"\b(?:restor\w*|operati\w*|back|return\w*|resum\w*|re.?open\w*|function\w*|open|available|working)\b",
    "purpose": r"\b(?:access|entry|reach|exit|enter|transfer|board|proceed|get|travel|ride|step.free|accessible)\b",
    "object": r"\b(?:signs?|buttons?|phones?|notice|shuttle|stair\w*|ramp|bell|kiosk|ticket|bus)\b",
    "temporal": r"\b(?:during|throughout|meantime|until|period|while|intermittent\w*)\b",
    "link": r"\b(?:to|through|by|for|via)\b",
}
RX = {k: re.compile(v, re.I) for k, v in PATTERNS.items()}


def features(m):
    f = {"bias": 1.0, "style:" + m.style: 1.0}
    for side, value in (("l", m.left), ("r", m.right)):
        ordered = tokens(value)
        words = (ordered[::-1] if side == "l" else ordered)[:18]
        if not words:
            f[side + ":empty"] = 1.
        for i, word in enumerate(words):
            weight = 1 / (1 + .26 * i)
            names = [word]
            if word in LEXICON:
                names.append("@" + LEXICON[word])
            for term in names:
                f.setdefault(side + ":" + term, weight)
                if i < 2:
                    f[side + str(i) + ":" + term] = .8
            if i:
                f.setdefault(side + ":" + words[i - 1] + "_" + word, weight)
        short = " ".join(words[:4][::-1] if side == "l" else words[:4])
        for key, pattern in RX.items():
            if pattern.search(value):
                f[side + "~" + key] = 1.0
                if pattern.search(short):
                    f[side + "!" + key] = 1.0
    return f


def training():
    return training_rows() + list(exercises())


def fit(rows):
    samples, frequency = [], Counter()
    for row in rows:
        wanted = {canonical(code) for code in row["expected"]}
        for m in mentions(row["text"]):
            f = features(m)
            # Do not let a long option list dominate the objective.
            samples.append((sum(key in wanted for key, _, _ in m.codes) / len(m.codes), f))
            frequency.update(f.keys())
    data = [(y, [(k, v) for k, v in f.items() if frequency[k] >= 3]) for y, f in samples]
    weights = Counter()
    rnd = random.Random(490)
    for epoch in range(34):
        rnd.shuffle(data)
        step = .1 / math.sqrt(1 + .32 * epoch)
        for y, row in data:
            residual = y - prob(sum(weights[k] * v for k, v in row))
            for k, v in row:
                weights[k] += step * (residual * v - .003 * weights[k])
    return {k: round(v, 8) for k, v in sorted(weights.items())}


def predict(text, weights):
    scores, evidence = {}, {}
    for m in mentions(text):
        p = round(prob(sum(weights.get(k, 0) * v for k, v in features(m).items())), 8)
        for code, a, b in m.codes:
            if code not in scores or p > scores[code]:
                scores[code] = p
                evidence[code] = [a, b]
    return dict(model=sorted(k for k, v in scores.items() if v >= THRESHOLD), scores=scores, evidence=evidence)


def load():
    data = json.loads(WEIGHTS.read_bytes())
    if data["threshold"] != THRESHOLD:
        raise ValueError("Check published role model version")
    return data["weights"]
