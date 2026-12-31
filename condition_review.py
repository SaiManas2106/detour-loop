"""Protect the trip comparison against mistaking a name for a travel mode.

The model, detail check, evidence and editor always use the original strings.
Only the optional condition interpreter receives this conservative view.
"""
import re

import evidence_scope as scope
from evidence_check import assess
from semantic_review import evaluate, preference


WORD = re.compile(r"\b(?:" + "|".join((*scope.MODES.values(), *scope.KIND.values())) + r")\b", re.I)
NAME_FOLLOWER = re.compile(
    r"(?:['’]s\b|\s+(?:inc|ltd|llc|transit|transportation|authority|district|corporation|company|customer|website|"
    r"ave(?:nue)?|boulevard|road|street|square|way|park|plaza|lane|drive|hall|court|hotel|museum)\b)", re.I)


def condition_text(text):
    """Treat ambiguous brand, organization and place tokens as unknown, never as another mode."""
    mixed = any(c.islower() for c in text)

    def neutral(match):
        word = match[0]
        if (mixed and word.isupper() and len(word) > 1) or NAME_FOLLOWER.match(text, match.end()):
            return "_"
        return word

    return WORD.sub(neutral, text)


def review(question, lines, prior):
    return scope.review(condition_text(question), {k: condition_text(v) for k, v in lines.items()}, prior)


def challenge(question, first, second, first_score, second_score):
    """Same paired diagnostic as the original freeze, applying the name guard to conditions only."""
    active = {"a": first, "b": second}
    baseline = evaluate(question, active, ["a"], {"a": first_score, "b": second_score})
    detail = bool(assess(question, {"a": first}, ["a"]).missing)
    model = preference(first_score, second_score) == "second"
    scoped = review(question, active, baseline)
    hint = model and "b" not in scoped.differences and scope.target_present(question, second)
    return detail or model, detail or bool(scoped.prompts) or hint or scoped.compare == "b"
