"""Ask about an unfilled gap without silently replacing earlier evidence."""
import math
import re

from evidence_scope import CLOCK, normal
from passage_support import LEAD, WEIGHTS, Decision, applicable, compare, features, linear
from semantic_review import MARGIN


def weak(scores, span):
    """Three negative logits and at most one-to-three fitted odds."""
    x = features(scores, span)
    return max(*scores, span) < 0 and linear(x, WEIGHTS) <= -LEAD


def compact(question, lines, scores, spans):
    """A portable comparator. Only intervene in an existing abstention."""
    result = compare(question, lines, scores, spans)
    if result.status == "abstain" and all(weak(scores[k], spans[k]) for k in lines):
        return Decision("ask", basis="agreement")
    return result


COMMON = frozenset(("what where which will when why whom who that this there these those with without want need "
                    "from answer have should some about they does able your into would could like take please "
                    "doing their ride service only").split())


def terms(text):
    return {w.rstrip("s") for w in re.findall(r"\b[a-z]{4,}\b", text) if w not in COMMON}


def witness(question, text):
    """A matching answer form or topic can stop a veto. Neither can establish sufficiency."""
    if re.search(r"\b(?:when|time|hours?|schedule)\b", question) and CLOCK.search(text):
        return True
    if re.search(r"\b(?:where|location|address|located|directions)\b", question) and re.search(
            r"\b(?:address|directions|street|avenue|blvd|road|boulevard|lane|postal code|postcode)\b", text):
        return True
    if re.search(r"\b(?:how much|price|fare|cost|charge)\b", question) and re.search(
            r"[$£€]\s*\d|\b\d+(?:\.\d+)?\s*(?:usd|cad|euros|cents|dollars)\b", text):
        return True
    topic = terms(question)
    return bool(topic) and 2 * len(topic & terms(text)) >= len(topic)


def assess(question, lines, scores, spans, direct):
    """A separate comparison. Inspect, abstain or ask for verification. Never approve a draft."""
    if lines.keys() != direct.keys() or not all(type(v) in (float, int) and math.isfinite(v) for v in direct.values()):
        raise ValueError("Require one finite verification score per passage")
    old = compare(question, lines, scores, spans)
    if old.status == "ask":
        return old
    protected = any(witness(normal(question), normal(t)) for t in lines.values())
    support = {k: linear(features(scores[k], spans[k]), WEIGHTS) for k in lines}

    def doubtful(k):
        # Require weak earlier evidence without strong support from the new check.
        return (weak(scores[k], spans[k]) and direct[k] < LEAD or
                support[k] < 0 and direct[k] < 0 and scores[k][0] < 0
                and min(support[k], direct[k]) <= -LEAD and spans[k] < MARGIN)

    missing = not protected and all(doubtful(k) for k in lines)
    if old.status == "inspect":
        k = old.line
        veto = (not protected and max(support[k], direct[k], scores[k][0]) < 0
                and max(spans[k], scores[k][1]) < MARGIN)
        if not veto:
            return old
        if not missing:
            return Decision("abstain", basis="unconfirmed")
    if missing:
        return Decision("ask", basis="no_support")

    first, second = sorted(direct, key=direct.get, reverse=True)[:2]
    if (direct[first] >= LEAD and direct[first] - direct[second] >= LEAD and support[first] >= 0
            and applicable(question, lines[first])):
        return Decision("inspect", first, "corroborated")
    return old
