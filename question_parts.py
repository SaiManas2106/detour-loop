"""Separate explicit passenger questions and retain their original wording and source IDs."""
import re
from dataclasses import dataclass
import math

from evidence_scope import normal
from passage_support import Decision, LEAD, applicable
from semantic_review import MARGIN
from single_passage import ANSWER, inspect

ASK = r"(?:who|what|when|where|why|which|how|can|could|does|do|is|are|should|may|must|will|would|has|have)"
# Do not split lists, inclusive alternatives, or statements followed by 'and' + a noun.
JOIN = re.compile(r"(?:(?<=\?)\s*(?:and\s+)?|(?:,\s*|\s+)and\s+|;\s+)"
                  r"(?=(?:(?:if (?:so|not),?|exactly)\s+)?" + ASK + r"\b)", re.I)
BOUND = re.compile(r"\b(?:if|unless|except|provided|otherwise|before|after|until|during|"
                   r"there|it|its|they|them|that|those|these|this|then|also|such|same)\b", re.I)


@dataclass(frozen=True)
class Scope:
    parts: tuple
    linked: bool


def scope(question):
    if not isinstance(question, str) or not question.strip() or len(question) > 2048:
        raise ValueError("Check question")
    parts = tuple(s.strip() for s in JOIN.split(question.strip()))
    if (len(parts) not in (2, 3) or any(len(re.findall(r"\w+", p)) < 3 or "?" in p.rstrip("?")
                                      for p in parts) or not re.search(r"\b"+ASK+r"\b", parts[0], re.I)):
        return Scope((), question.count("?") > 1 or len(parts) > 1)
    return Scope(parts, bool(BOUND.search(question)))


def assess(q, lines, scores, spans, checks, topics):
    """Compare with the frozen standalone decision. Never promote a runner-up after a veto."""
    if lines.keys() != topics.keys() or any(type(t) not in (int, float) or
            not math.isfinite(t) or abs(t) > 1 for t in topics.values()):
        raise ValueError("Require one topic score per current passage")
    prior, evidence = inspect(q, lines, scores, spans, checks)
    if len(lines) == 1:
        k = next(iter(lines))
        if evidence[k].status == "corroborated" and topics[k] >= .65 and applicable(q, lines[k]):
            return Decision("inspect", k, "single_corroborated")
        return prior
    if prior.status == "inspect":
        k = prior.line
        if checks[k] < -LEAD and topics[k] < .55:
            return Decision("abstain", basis="different_topic")
    if prior.status != "abstain":
        return prior
    # Look for implied evidence only when three different signals agree on a clear winner.
    k = max(topics, key=topics.get)
    others = set(lines) - {k}
    if (topics[k] >= .65 and topics[k] - max(topics[j] for j in others) >= .04
            and checks[k] >= LEAD and checks[k] - max(checks[j] for j in others) >= LEAD
            and scores[k][1] >= LEAD and scores[k][1] - max(scores[j][1] for j in others) >= LEAD
            and spans[k] >= -MARGIN and evidence[k].support >= -LEAD
            and not ANSWER.match(normal(lines[k])) and applicable(q, lines[k])):
        return Decision("inspect", k, "indirect_agreement")
    return prior


def combine(q, lines, read):
    """A review map only. Keep the whole question and each piece separate, even when they disagree."""
    split = scope(q)
    def one(text):
        decision = assess(text, lines, *read(text, lines))
        return dict(status=decision.status, suggestion=decision.line, basis=decision.basis)
    whole = one(q)
    parts = [one(p) for p in split.parts]
    missing = [i+1 for i, d in enumerate(parts) if d["suggestion"] is None]
    ids = list(dict.fromkeys(d["suggestion"] for d in [whole, *parts] if d["suggestion"] is not None))
    guidance = ("check_shared_context" if split.linked else "check_missing_parts" if missing
                else "read_together" if parts else whole["status"])
    return dict(whole=whole, parts=parts, unresolved=missing, cited_ids=ids, guidance=guidance,
                manual_review_required=True)
