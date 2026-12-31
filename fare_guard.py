"""Conservative deployment of fare_policy. Keep the original warning on uncertain scope."""
from dataclasses import replace
import re

import answer_roles
import fare_policy as policy
from fare_policy import words, normal

# Restrictions can describe the product, customer, channel or journey.
# A fare for one group never establishes the policy for another.
QUALIFIERS = policy.AUDIENCES + policy.ITEMS + (
    r"online|web(?:site)?|internet|through (?:the |our )?site",
    r"app|mobile application|smartphone",
    r"employees?|staff|workers?|work(?:ing)? (?:at|for|in)|personnel",
    r"members?|membership|subscribers?",
    r"airport\w*", r"one[ -]way|single (?:journey|trip|ticket)",
    r"promo(?:tional)? codes?|discount codes?|vouchers?|coupons?",
    r"in person|offline|at (?:a |the )?(?:ticket )?(?:counter|office)",
    r"on[ -]?board|on the (?:bus|train|coach)|from (?:a |the )?driver",
    r"off[ -]?peak", r"weekends?", r"weekdays?",
)
BENEFITS = ("discount amount", "discount availability", "eligibility", "required proof", "claim process")


def bound(question, passage, fact):
    """Require the policy, product and question qualifiers together, including negative answers."""
    q = normal(question)
    anchors = tuple(p for p in QUALIFIERS if words(p, q))
    # Do not let a discount limited to a narrower group settle an unqualified question.
    if fact.fact in BENEFITS and not anchors and any(words(p, normal(passage)) for p in QUALIFIERS):
        return False
    if fact.fact in BENEFITS:
        # Keep the original item semantics. These extra constraints restrict which statement qualifies.
        for clause in re.split(r"(?<=[.!?;])\s+|\s+(?:whereas|but|however|while)\s+", normal(passage)):
            if (all(words(a, clause) for a in anchors) and policy.relevant(clause, fact)
                    and policy.supports(fact, q, clause)
                    and (not policy.days(q) or not policy.days(clause)
                         or not policy.days(q).isdisjoint(policy.days(clause)))):
                return True
        return False
    return policy.fits(question, passage, replace(fact, anchors=tuple(dict.fromkeys(fact.anchors + anchors))))


def review(question, lines, selected, scores):
    fact = policy.classify(question)
    if fact is None:
        return answer_roles.review(question, lines, selected, scores)
    proposed = policy.review(question, lines, selected, scores)
    chosen = proposed.scoped.original.selected
    old = answer_roles.review(question, lines, chosen, scores)
    matches = {k for k in lines if proposed.matches.get(k)}
    rejected = {k for k in matches if not bound(question, lines[k], fact)}
    if rejected:
        # A rival about a different product must not silence an alert, supply missing
        # details or block an independently sufficient selection.
        if (rejected.intersection(chosen) or proposed.compare in rejected
                or any(rejected.intersection(proposed.checks.cues[k])
                       for k in proposed.checks.outside if k not in old.checks.outside)):
            return old
        proposed = replace(proposed, matches={k: () if k in rejected else v for k, v in proposed.matches.items()})
    if proposed.explained != old.explained:
        # Avoid clearing a cue on a weakly ranked passage, or borrowing a fact across selections.
        if len(chosen) != 1 or chosen[0] not in matches:
            return old
        if any(all(a > b for a, b in zip(scores[k], scores[chosen[0]])) for k in lines if k not in chosen):
            return old
    if proposed.compare is not None and proposed.compare != old.compare:
        # A lexical match alone is insufficient to interrupt an editor. Ties and splits abstain.
        if not all(a > b for k in chosen for a, b in zip(scores[proposed.compare], scores[k])):
            return old
    return proposed
