"""Cross-model checks on a single passage. Never read its position or the removed text."""
from dataclasses import dataclass
import math
from answer_form import evaluate
from fact_evidence import examine
from passage_support import Decision, features, linear
from semantic_review import LIMIT
from single_passage import vector


COLUMNS = ("bias", "inference", "relevance", "span", "direct", "topic", "q_share",
           "phrase", "polar", "aligned", "unmatched", "short_polar", "missing_form",
           "multiple", "unverified_detail", "located_detail", "low_agreement", "high_agreement")


def bounded(n):
    if type(n) not in (int, float) or not math.isfinite(n):
        raise ValueError("Check evidence signals")
    return round(min(3., max(-3., n)), 5)


def inputs(question, passage, scores, margin, check, topic):
    if not all(isinstance(s, str) and s.strip() for s in (question, passage)):
        raise ValueError("Missing question or passage")
    base = features(scores, margin)
    if type(topic) not in (int, float) or not -1.001 <= topic <= 1.001 or type(check) not in (int, float):
        raise ValueError("Check evidence signals")
    x = vector(question, passage, base)
    cross = [*base[1:], bounded(check/3)]
    evidence = examine(question, passage)
    return [*base, cross[-1], bounded((topic-.65)*8), x[4], *x[6:10], x[13], x[11], x[15],
            int(evidence.state not in ("candidate_sentence", "review_context")), int(bool(evidence.span)),
            min(cross), max(cross)]


# Reproduce with tools/fit_sufficiency.py. Margins describe this sampling method, not probabilities.
WEIGHTS = (0.97907661, 0.8385459, 0.5890366, 0.31809485, -0.11217654, 0.6105316,
           -1.16131883, -0.55146568, -1.10688271, 0.38685553, -0.836666, 0.74440812,
           -0.15563719, -0.00981944, -1.41552312, 0.24219754, 0.07882357, 0.59666228)
LOW = -math.log(9)
VERY_LOW = -math.log(19)


@dataclass(frozen=True)
class Assessment:
    margin: float
    detail_unverified: bool
    inference: float

    @property
    def weak(self):
        return self.margin < LOW or (
            self.margin < 0 and self.detail_unverified and self.inference < .5)


def assess(x, weights=WEIGHTS):
    return Assessment(linear(x, weights), bool(x[COLUMNS.index("unverified_detail")]), x[1])


def apply(previous, evidence):
    """Do not switch to a runner-up. Ask only when every remaining passage looks insufficient."""
    if not evidence or previous.line is not None and previous.line not in evidence:
        raise ValueError("Check current passages")
    if previous.status == "ask":
        return previous
    if all(v.margin < VERY_LOW for v in evidence.values()):
        return Decision("ask", basis="all_below_floor")
    if previous.line is not None and evidence[previous.line].weak:
        return Decision("abstain", basis="weak_fact_support")
    return previous


def compare(question, lines, signals):
    if (not 1 <= len(lines) <= LIMIT or len(signals) != 4 or
            any(s.keys() != lines.keys() for s in signals)):
        raise ValueError("Expected complete evidence for current passages")
    evidence = {k: assess(inputs(question, text, *(s[k] for s in signals))) for k, text in lines.items()}
    old = evaluate(question, lines, *signals)
    return old, apply(old, evidence), evidence
