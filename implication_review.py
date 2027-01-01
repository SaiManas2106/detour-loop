"""Check whether an instruction already addresses a simple transaction question."""
from dataclasses import replace
import re

import booking_review as booking
from evidence_check import Check
from evidence_scope import normal
from fare_policy import BOOK, NOTICE, SELL, CHANGE, CANCEL, words
from request_review import SPLIT, WHY
from semantic_review import pair

# A comparison can prefer a longer paraphrase to a shorter, actionable reply.
# Keep the longer text in view. A cue about eligibility, price or trip conditions
# is never cleared by these transaction instructions.
WINDOW = r"advance|before|ahead|prior|pre[ -]?book\w*"
SALE = r"buy|sell|purchase|available for purchase|sold|purchased|obtain"
DAY = r"on (?:the )?day|day of (?:travel|departure)|when you (?:arrive|board)|at boarding|upon arrival|on arrival"
WALK = r"walk[ -]?(?:ups?|ins?)|without (?:a |an )?(?:prior |advance )?(?:reservations?|bookings?)"
LOCATIONS = (
    (booking.WEB, "online booking"),
    (booking.COUNTER, "ticket office sales"),
    (r"phone|telephone|call(?:ing)?", "phone booking"),
    (r"driver|on[ -]?board", "sales on board"),
    (r"app", "in-app booking"),
)
DISALLOWED = (r"costs?|charged?|fees?|payment\w*|price|refund\w*|discount\w*|deposits?|cash|card|"
              r"save|money|cheaper|program\w*|scheme|assistance|if|unless|special|account|problem|already|delay\w*|miss\w*|late|how many|how much|"
              r"how long|what time|how far|when|who|why|first|last|can i still|voucher\w*|available seats?")


def evidence(question, passage):
    """Return a type of supporting instruction. The text is still for a person to interpret."""
    q, text = normal(question), normal(passage)
    if (not booking.aligned(q, text) or len([s for s in SPLIT.split(q) if s.strip()]) != 1
            or q.count("?") > 1 or WHY.search(q) or words(DISALLOWED, q)
            or not words(SELL+r"|tickets?", q)):
        return None
    # A sale for a different product or class of rider can be explicit but insufficient.
    for pattern in (*booking.AUDIENCES, r"tours?|attractions?", r"residen\w*", r"membership|members?",
                    r"promotional|packages?|bundles?", r"intermediate|upgrades?|special events?"):
        if words(pattern, text) and not words(pattern, q):
            return None
    questions = [p for p, _ in LOCATIONS if words(p, q)]
    if len(questions) > 1:
        return None
    scope = [p for p in booking.SPECIAL if words(p, q)]
    simple = words(r"^can|^may|^is|^are|^do|^must|^where|^how|^will", q)
    if not simple or words(CHANGE+"|"+CANCEL+r"|details?|booking number|reference|registration|status|separately", q):
        return None
    requirement = words(booking.OBLIGATION, q)
    for statement in re.split(r"(?<=[.!?;])\s+|\s+(?:whereas|while)\s+", text):
        def has(*parts):
            return all(words(p, statement) for p in (*scope, *parts))

        if words(CHANGE+"|"+CANCEL+r"|refund\w*|deposits?|no[ -]?show|already booked|existing bookings?", statement):
            continue
        if words(r"print\w*|paper|hard copy", q):
            if has(r"show|present|display|scan|provide|give", r"phone|screen|mobile|name|qr|digital|electronic",
                   r"instead|simply|only|enough|sufficient|just|either|or") and not words(r"and (?:a )?print\w*", statement):
                return "alternative to a printout"
            continue
        if words(r"someone else|another person|on behalf", q):
            if has(r"enter|give|provide|use", r"(?:their|passenger.s|travell?er.s) (?:name|contact|details|information)"):
                return "whose details to enter"
            continue
        if words(r"multiple|several|more than one|at once", q):
            if has(r"enter|select|book|choose", r"number of (?:passengers|tickets|vehicles|seats|people)"):
                return "how to specify a quantity"
            continue
        if words(r"confirm\w*|receiv\w*|deliver\w*|sent|emailed|e-mail", q):
            if (not words(r"confirm\w*", q) and has(r"ticket\w*", r"download|access|retrieve|find",
                                                    r"app|account|email|inbox|portal")):
                return "where to retrieve a ticket"
            continue
        if words(r"need to bring|carry|show|use|allowance|add|included|identity|transferable|baggage|luggage", q):
            continue
        if requirement and not questions and words(booking.RESERVE, q):
            if (has(WALK, r"availability|available|accept\w*|possible|welcome|board|permitted|allowed")
                    or has(DAY, SALE, r"tickets?")):
                return "travel without a prior reservation"
        if requirement or words(r"how early|how soon|cut[ -]?off|scheduled", q):
            continue
        if words(DAY, q):
            if has(DAY, SALE, r"tickets?"):
                return "day-of-travel sales"
            continue
        if words(WINDOW, q):
            continue
        if questions and words(booking.WEB, q) and has(booking.RESERVE, r"phone|telephone|in person",
                                                        r"must|required|require|only|exclusively"):
            if not words(booking.WEB, statement):
                return "a required alternative to online booking"
        for channel, label in LOCATIONS:
            if questions and channel != questions[0]:
                continue
            if (not questions and not words(r"where|how", q)) or (questions and words("how", q)):
                continue
            if has(channel, SELL, r"visit|call|buy|purchase|^book|can book|book online|select|click|sold",
                   r"tickets?|trips?|journeys?|rides?|reservations?|travel|transport\w*|book online|book via|book by"):
                return label
    return None


def expand(before, question, lines, scores):
    ids = before.scoped.original.selected
    cues = before.checks.missing + before.checks.outside
    if (len(ids) != 1 or len(lines) < 2 or not before.paired or before.scoped.prompts
            or before.scoped.preferred is not None or not set(cues) <= {BOOK, NOTICE}
            or not cues and before.compare is None):
        return before
    chosen, = ids
    if max(pair(scores[chosen])) < 0:
        return before
    reason = evidence(question, lines[chosen])
    if not reason:
        return before
    request = replace(before.request, kinds=(reason,), form=reason)
    return replace(before, request=request, matches={k: (reason,) if k == chosen else () for k in lines},
                   explained=before.explained + cues, compare=None, paired=False,
                   checks=Check({k: v for k, v in before.checks.cues.items() if k not in cues}, (), ()))


def review(question, lines, selected, scores):
    return expand(booking.review(question, lines, selected, scores), question, lines, scores)
