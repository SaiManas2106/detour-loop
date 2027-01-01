"""Estimate absolute support separately from retrieval. Never clears a warning or replaces a citation."""
from dataclasses import dataclass
import math
import re

import evidence_scope as scope
from condition_review import condition_text
from evidence_pointer import locate
from response_review import conflicts
from semantic_review import MARGIN, pair

# Reproduce with tools/fit_passages.py on the frozen historical scores.
WEIGHTS = (0.02168934, 0.90618511, 0.73479316, 0.50189066)
# These are thresholds on a fitted logit, not a promise of calibrated probabilities.
LEAD = math.log(3)
LOW = math.log(9)
POLAR = re.compile(r"^(?:do|did|does|am|is|are|can|could|will|would|may|should|must|has|have|was|were)\b")
REPLY = re.compile(r"^(?:yes|no|absolutely|certainly|of course|unfortunately)\b")


FEATURES = ("bias", "question", "relevance", "answer span")


def features(scores, margin):
    """Bound each frozen logit. No text, word overlap, source or retrieval position enters the fit."""
    a, b = pair(scores)
    if type(margin) not in (int, float) or not math.isfinite(margin):
        raise ValueError("Invalid answer span score")
    return [1, *(round(max(-3.0, min(3.0, z/scale)), 5) for z, scale in ((a, 2), (b, 6), (margin, 3)))]


def linear(row, weights):
    return math.fsum(x*w for x, w in zip(row, weights, strict=True))


@dataclass(frozen=True)
class Decision:
    status: str
    line: object = None
    basis: str = ""


def applicable(question, passage):
    q, t = scope.normal(question), scope.normal(passage)
    return (not conflicts(q, t) and scope.target_present(question, passage)
            and not scope.applicability(condition_text(question), condition_text(passage)).conflicts)


def compare(question, lines, scores, margins):
    """Check all passages independently before deciding whether to show one or request evidence."""
    if not isinstance(question, str) or not question.strip() or any(
            key is None or not isinstance(text, str) or not text.strip() for key, text in lines.items()):
        raise ValueError("Require a question and complete passages")
    original = locate(question, lines, scores, margins)
    support = {k: linear(features(scores[k], margins[k]), WEIGHTS) for k in lines}
    first, second = sorted(support, key=support.get, reverse=True)[:2]
    best = support[first]
    clear = best - support[second] >= LEAD
    if best <= -LOW:
        return Decision("ask", basis="all_weak")

    if original is not None:
        k = original.line
        if support[k] >= 0:
            return Decision("inspect", k, "supported_vote")
        if k == first and clear:
            return Decision("inspect", k, "relative_lead")
        # A direct reply or strong indirect answer can have weak word alignment.
        if support[k] > -LOW and (margins[k] >= MARGIN or (
                scores[k][1] >= 0 and POLAR.search(scope.normal(question)) and REPLY.search(scope.normal(lines[k])))):
            return Decision("inspect", k, "reply")
        return Decision("abstain", basis="weak_vote")

    # Recover only a unique, well-separated passage. Keep every earlier trip constraint.
    if best >= 0 and clear and applicable(question, lines[first]):
        return Decision("inspect", first, "support_lead")
    return Decision("abstain", basis="uncertain")
