"""Small supervised lift-role model. Pure Python, no desk verdicts or model server."""
from collections import Counter
import json
import math
from pathlib import Path
import random
import re

from language import candidates, canonical, RX

ROOT = Path(__file__).resolve().parent
WEIGHTS = ROOT / "data" / "lift-weights.json"
TRAIN = ("english-dev", "english-test", "english-final", "passenger-eval", "sign-tests",
         "real-boston", "real-recent", "real-whole", "real-network", "outage-exercises")
THRESHOLD = .45
# Word classes let infrequent verbs share statistical weight with familiar
# ones. They are features, not decisions. No class can force a prediction.
CLASSES = {
    "ride": "take taking board use using ride via catch choose transfer utilise utilize",
    "travel": "reach go cross continue walk proceed travel head turn enter access exit follow leave",
    "place": "beside behind opposite past near by alongside between outside beyond underneath",
    "condition": "if once when until after before unless",
    "negative": "no not never avoid except without bypass skip refrain",
    "status": "operational working restored returned available open operating reopened back",
    "outage": "closed unavailable broken down failed blocked damaged offline inoperative shutdown outage inaccessible faulty inoperable suspended shut malfunctioning",
    "work": "maintenance repairs repair staff contractor engineers inspection service replacement works",
    "object": "stairs bus bell button sign phone point bench escalator ramp shuttle",
    "choice": "alternative alternate instead recommended recommend nearest option",
    "equipment": "elevator elevators lift lifts elev elv",
}
LEXICON = {word: category for category, terms in CLASSES.items() for word in terms.split()}


def tokens(text):
    return ["#" if any(ch.isdigit() for ch in t) else t.casefold()
            for t in re.findall(r"[a-zA-Z0-9]+(?:['’][a-z]+)?", text)]


def features(text, start, end):
    # The whole list shares its local context. Never learn equipment numbers,
    # operator metadata, station labels, source URLs or reference answers.
    left = re.split(r"[.!?;\n]", text[:start])[-1]
    right = re.split(r"[.!?;\n]", text[end:])[0]
    if not left.strip() and "\n" in text[:start]:
        left = re.split(r"[.!?;\n]", text[:start].rstrip())[-1][-80:]
    sides = {"L": tokens(left)[-14:][::-1], "R": tokens(right)[:14]}
    f = Counter({"bias": 1})
    phrase = text[start:end]
    if re.fullmatch(r"[a-zA-Z]", phrase):
        f["code-first"] = 1
    if len(phrase) > 1 and not sides["R"]:
        f["end-of-step"] = 1
    for side, words in sides.items():
        if not words:
            f[side + ":empty"] = 1
        for i, word in enumerate(words):
            weight = 1 / (1 + i * .22)
            if word in LEXICON:
                f[side + ":any:" + LEXICON[word]] = 1
            for value in (word, "@" + LEXICON[word] if word in LEXICON else None):
                if not value:
                    continue
                f[side + ":" + value] = max(f[side + ":" + value], weight)
                if i < 2:
                    f[side + str(i) + ":" + value] = 1
            if i:
                f[side + ":" + words[i-1] + "_" + word] = weight
    return f


def events(text, grammar=RX):
    for start, end, group in candidates(text, rules=grammar):
        f = features(text, start, end)
        for raw, i in group:
            code = canonical(raw)
            if code:
                yield code, (i, i + len(raw)), f


def prob(x):
    return 1.0 / (1.0 + math.exp(-max(-40, min(40, x))))


def predict(text, weights, grammar=RX):
    scores = {}
    evidence = {}
    for code, span, f in events(text, grammar):
        p = prob(sum(weights.get(k, 0) * v for k, v in f.items()))
        if code not in scores or p > scores[code]:
            scores[code] = p
            evidence[code] = list(span)
    return dict(model=sorted(k for k, p in scores.items() if p >= THRESHOLD),
                scores={k: round(v, 8) for k, v in scores.items()}, evidence=evidence)


def train(rows):
    # Stochastic gradient descent on binary cross-entropy, seeded for replay.
    samples, frequency = [], Counter()
    for row in rows:
        expected = {canonical(c) for c in row["expected"]}
        for code, _, f in events(row["text"]):
            samples.append((code in expected, f))
            frequency.update(f.keys())
    # No singleton words in the model. This also reduces memorization.
    examples = [(y, [(k, v) for k, v in f.items() if frequency[k] >= 3]) for y, f in samples]
    weights = Counter()
    rnd = random.Random(490)
    for epoch in range(36):
        rnd.shuffle(examples)
        step = .13 / math.sqrt(1 + .3 * epoch)
        for y, fv in examples:
            error = y - prob(sum(weights[k] * v for k, v in fv))
            for k, v in fv:
                weights[k] += step * (error * v - .003 * weights[k])
    return {k: round(w, 8) for k, w in sorted(weights.items())}


def training_rows():
    return [row for name in TRAIN for row in json.loads((ROOT / "data" / (name + ".json")).read_bytes())]
