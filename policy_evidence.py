"""Add an implied policy to inspect only in an empty slot. Never displace a prior decision."""
import re

from evidence_scope import normal
from passage_support import Decision, LEAD, applicable
from question_parts import assess, scope
from semantic_review import MARGIN
from single_passage import ANSWER, inspect

CUE = re.compile(
    r"\b(?:must|only|except|unless|needs?|instead|available|purchase|pay|require[ds]?|able|call|before|"
    r"after|buy|may|contact|can|otherwise|without|book|reserve|through|permitted|visit|includes?|allows?|"
    r"allowed|when|if|by|provides?|provided|offers?|per|return|show)\b")


def supplement(q, lines, scores, spans, checks, topics):
    prior, evidence = inspect(q, lines, scores, spans, checks)
    proposal = assess(q, lines, scores, spans, checks, topics)
    if prior.status != "abstain" or len(lines) < 2:
        return prior
    if proposal.status == "inspect":
        return proposal
    if scope(q).parts:
        return prior
    # A passage can imply an answer by specifying the rule, action or consequence.
    # Require the same clear winner in relevance and direct verification.
    k = max(checks, key=checks.get)
    others = set(lines) - {k}
    t = normal(lines[k])
    if (checks[k] >= 0 and checks[k] - max(checks[j] for j in others) >= LEAD
            and scores[k][1] - max(scores[j][1] for j in others) >= LEAD
            and topics[k] >= .65 and (scores[k][1] >= LEAD or topics[k] - max(topics[j] for j in others) >= .04)
            and spans[k] >= -MARGIN and evidence[k].support >= -LEAD
            and not ANSWER.match(t) and CUE.search(t) and applicable(q, lines[k])):
        return Decision("inspect", k, "policy_evidence")
    return prior
