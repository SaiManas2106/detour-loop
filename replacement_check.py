"""Assess a replacement only after its predecessor disappears from the same review."""
import math

from passage_support import Decision
from sufficiency import compare


def replacement(previous, removed, current, prior_evidence, remaining):
    """The old line can raise a concern but cannot support its own replacement."""
    if removed not in prior_evidence or not remaining or set(remaining) != set(prior_evidence) - {removed}:
        raise ValueError("Require one withdrawal and no additions")
    if any(v != prior_evidence[k] for k, v in remaining.items()):
        raise ValueError("Passage evidence changed during withdrawal")
    if current.line is not None and current.line not in remaining:
        raise ValueError("Stale suggestion")
    if previous.line != removed or current.line is None:
        return current
    candidate = remaining[current.line]
    drop = prior_evidence[removed].margin - candidate.margin
    if (candidate.weak or (drop > math.log(9) and candidate.margin < 0)
            or (drop > math.log(3) and candidate.detail_unverified)):
        if all(v.margin < 0 for v in remaining.values()):
            return Decision("ask", basis="lost_support")
        return Decision("abstain", basis="check_replacement")
    return current


def withdraw(question, lines, signals, removed):
    """Use one score snapshot. Never reinsert the old text into the remaining set."""
    if removed not in lines or len(lines) < 2:
        raise ValueError("Select one current line")
    prior, _, evidence = compare(question, lines, signals)
    left = {k: t for k, t in lines.items() if k != removed}
    values = tuple({k: group[k] for k in left} for group in signals)
    current, _, remaining = compare(question, left, values)
    return prior, current, replacement(prior, removed, current, evidence, remaining)
