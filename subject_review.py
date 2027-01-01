"""Ask for evidence of a specific missing subject. Preserve short and indirect remedies."""
from dataclasses import replace
import math
import re

from evidence_check import Check
from evidence_scope import normal
from request_review import SPLIT
from semantic_review import MARGIN, pair
from support_review import subjects

# Common context can occur in nearly every transport answer.
GENERAL = {"reservations", "schedules", "changes", "boarding", "delays", "connections", "return trip"}
INDIRECT = re.compile(r"\b(?:if|unless|without|instead|why|what happens|what .{0,26}(?:info\w*|documents?|proof))\b")
RESPONSE = re.compile(r"^(?:no|yes|of course|sure|certainly|absolutely|unfortunately|sorry|it depends|never)\b")
PRICE = re.compile(r"\b(?:free|complimentary|rates?|fares?|no charge|save|full price|half price)\b|%")

# These refine the subject of the request. The rest of the desk still uses the frozen taxonomy.
EXTRA = {
    "meals": r"diet\w*|cater\w*|allerg\w*|vegetarian|vegan|gluten\w*",
    "animals": r"muzzles?|carriers? for pets|veterinar\w*",
    "cycles": r"bike[ -]?racks?|pedal\w*",
    "receipts": r"receipts?|invoic\w*|proof of payment",
    "identification": r"identit\w*|photo\w*|verif\w*|certificat\w*",
    "ticket delivery": r"print\w*|e[ -]?tickets?|paperless|digital tickets?|mobile tickets?|bar[ -]?codes?|qr",
    "route coverage": r"routes?|destinations?|stops?|itinerar\w*",
    "contact details": r"helplines?|contact (?:details?|number)|phones?|telephone\w*|e[ -]?mail\w*",
    "safety": r"safe\w*|emergenc\w*|seat[ -]?belts?|life[ -]?jackets?",
    "power supply": r"batter\w*|outlets?|sockets?|charg(?:e|ing) points?",
    "accessibility": r"adapted|ada|step[ -]?less|walker\w*|scooters?",
}
EXTRA_PATTERNS = {k: re.compile(r"\b(?:"+v+r")\b") for k, v in EXTRA.items()}


def topics(text):
    return subjects(text) | {k for k, p in EXTRA_PATTERNS.items() if p.search(text)}


def gaps(question, passage, scores, margin):
    nli, rank = pair(scores)
    if type(margin) not in (float, int) or not math.isfinite(margin):
        raise ValueError("Invalid answer reader score")
    if max(nli, rank, margin) >= 0 or min(rank, margin) > -MARGIN:
        return ()
    q, t = normal(question), normal(passage)
    # A conditional question can be answered by giving the remedy alone.
    if INDIRECT.search(q) or len(t.split()) < 4 or len([v for v in SPLIT.split(q) if v.strip()]) != 1:
        return ()
    asked, offered = topics(q), topics(t)
    concrete = asked - GENERAL
    if not concrete or asked & offered:
        return ()
    if "discounts" in concrete and PRICE.search(t):
        return ()
    # A short affirmative or refusal can have no repeated subject.
    if RESPONSE.search(t) and (not offered - GENERAL or max(rank, margin) > -MARGIN):
        return ()
    return tuple(sorted(concrete))


def expand(before, question, lines, scores, read):
    if before.paired or before.checks.action != "review" or before.compare is not None:
        return before
    selected = before.scoped.original.selected
    if any(max(pair(scores[i])) >= 0 for i in selected):
        return before
    for i in selected:
        missing = gaps(question, lines[i], scores[i], read(question, lines[i]))
        if not missing:
            return before
    reason = "support for " + ", ".join(missing)
    return replace(before, paired=True, checks=Check({**before.checks.cues, reason: ()}, (reason,), ()))
