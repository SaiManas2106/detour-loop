"""Learn the role of labelled bulletin fields and show conflicting source spans."""
import json
from pathlib import Path
import re

import transit_reader as base

WEIGHTS = Path(__file__).resolve().parent / "data/bulletin-weights.json"
THRESHOLD = base.THRESHOLD
contextualize = base.contextualize
# A feature can change the logit, never force a particular prediction.
_FIELDS = {
    "affected": r"\b(?:affect\w*|impact\w*|concerne\w*|indispon\w*|panne|defaut|intervention|"
                r"st[oö]rung\w*|betroffen\w*|gesperrt\w*|ausfall\w*|closure|outage|unavailable)\b",
    "option": r"\b(?:alternativ\w*|ausweich\w*|itineraires?|report|solutions?|substitute|detour)\b",
    "schedule": r"\b(?:inspection|maintenance|travaux|renovation|wartung|schedule|reparatur)\b",
}
LABELS = {k: re.compile(v) for k, v in _FIELDS.items()}
PHRASES = {
    "passage": r"動線|动线|無障礙|无障碍|改由|通行|經由|通過|経由|バリアフリー",
    "movement": r"進出|前往|进出|出入|到達|出站|進站|乗換",
    "restriction": r"不能|できない|禁止|暫停|关闭|關閉|停用|故障",
}


def header(text, start):
    intro = text[text.rfind("\n", 0, start) + 1:start]
    m = re.match(r"\s*([^:\n：|]{1,52})\s*[:：|]", intro)
    return base.fold(m[1].strip()) if m else ""


def extra(text, mention):
    title = header(text, mention.codes[0][1])
    f = {"field:" + name: 1. for name, rx in LABELS.items() if rx.search(title)}
    if "field:affected" in f and "field:option" in f:
        f["field:mixed"] = 1.
    for name, pattern in PHRASES.items():
        if re.search(pattern, mention.left + " " + mention.right):
            f["phrase:" + name] = 1.
    return f


def logit(m, weights):
    f = base.features(m)
    return sum(weights.get(k, 0) * f[k] for k in sorted(f))


def predict(text, weights):
    return classify(text, weights, contextualize, extra)


def classify(text, weights, extract, encode):
    scores, evidence, affected = {}, {}, {}
    for m in extract(text):
        f = encode(text, m)
        adjustment = sum(weights.get(k, 0) * v for k, v in f.items())
        p = round(base.prob(logit(m, weights) + adjustment), 8)
        for key, a, b in m.codes:
            if "field:affected" in f and "field:option" not in f:
                affected.setdefault(key, []).append([a, b])
            if key not in scores or p > scores[key]:
                scores[key] = p
                evidence[key] = [a, b]
    recommendations = sorted(k for k, p in scores.items() if p >= THRESHOLD)
    # Warn after scoring. A printed self-reference must remain inspectable.
    conflicts = [dict(id=k, affected_spans=affected[k], recommendation_span=evidence[k])
                 for k in recommendations if k in affected and evidence[k] not in affected[k]]
    return dict(model=recommendations, scores=scores, evidence=evidence, conflicts=conflicts)


def load():
    saved = json.loads(WEIGHTS.read_bytes())
    if saved["threshold"] != THRESHOLD:
        raise ValueError("Check bulletin reader threshold")
    return {**base.load(), **saved["weights"]}
