"""Read the same compound question before and after removing one line. No draft mutation."""
from dataclasses import dataclass
import re

from evidence_scope import normal
from passage_support import applicable, Decision
from question_parts import Scope, scope, assess
from single_passage import ANSWER, verify


def separate(question):
    """Keep earlier splits and recognize complete question sentences with introductory clauses."""
    old = scope(question)
    if old.parts or not question.strip().endswith("?") or question.count("?") not in (2, 3):
        return old
    # Retain exact text including its punctuation. An ambiguous reference needs an editor.
    pieces = tuple(p.strip() for p in re.split(r"(?<=\?)\s+", question.strip()))
    if (len(pieces) != question.count("?") or any(len(re.findall(r"\w+", p)) < 3 or
            not p.endswith("?") or p.count("?") != 1 for p in pieces)):
        return old
    return Scope(pieces, True)


@dataclass(frozen=True)
class Part:
    status: str
    suggestion: object
    basis: str


def recognize(text, lines, scores, spans, checks, topics):
    """Additional evidence for implied answers. Only break a prior abstention on strict agreement."""
    prior = assess(text, lines, scores, spans, checks, topics)
    if (prior.status != "abstain" or len(lines) < 2 or separate(text).parts
            or text.count("?") > 1):
        return prior
    k = max(topics, key=topics.get)
    # A topically close line alone proves very little. Require four independent strict rankings.
    leaders = ({key: value[1] for key, value in scores.items()}, spans, checks, topics)
    if (topics[k] < .65 or any(signal[k] <= max(0, max(v for j, v in signal.items() if j != k))
                               for signal in leaders)
            or ANSWER.search(normal(lines[k])) or not applicable(text, lines[k])):
        return prior
    return Decision("inspect", k, "implied_agreement")


def _part(text, lines, signals, previous=None):
    """Prior references are scoped to this call. Reuse never outranks a fresh request or suggestion."""
    if not lines:
        return Part("ask", None, "no_passages")
    decision = recognize(text, lines, *signals)
    if previous is not None and decision.status == "abstain" and previous.suggestion in lines:
        k = previous.suggestion
        evidence = verify(text, lines[k], *(values[k] for values in signals[:3]))
        if evidence.status != "weak" and applicable(text, lines[k]):
            return Part("inspect", k, "still_present")
    return Part(decision.status, decision.line, decision.basis)


def trace(question, lines, read, withdraw=None):
    """No client-supplied previous state. Subset scores only for identical text and unchanged question."""
    if not lines or None in lines:
        raise ValueError("Check evidence IDs")
    split = separate(question)
    if not split.parts:
        return None
    if withdraw is not None and withdraw not in lines:
        raise ValueError("Check withdrawal ID")
    remaining = {k: v for k, v in lines.items() if k != withdraw}
    before, after = [], []
    for text in split.parts:
        original = read(text, lines)
        current = _part(text, lines, original)
        before.append(current)
        if withdraw is not None:
            subset = tuple({k: values[k] for k in remaining} for values in original)
            after.append(_part(text, remaining, subset, current))

    def view(rows):
        return dict(parts=[vars(row) for row in rows],
                    suggestions=[row.suggestion for row in rows],
                    requests=[i for i, row in enumerate(rows, 1) if row.status == "ask"],
                    unresolved=[i for i, row in enumerate(rows, 1) if row.suggestion is None],
                    retained=[i for i, row in enumerate(rows, 1) if row.basis == "still_present"])

    result = dict(current=view(before), shared_context=split.linked, manual_review_required=True)
    if withdraw is not None:
        removed = [i for i, row in enumerate(before, 1) if row.suggestion == withdraw]
        result.update(after=view(after), removed=withdraw, recheck=removed)
    return result
