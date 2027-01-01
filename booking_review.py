"""Resolve only a booking cue that has evidence for the requested operation. No automatic approval."""
from dataclasses import replace
import re

import detail_review
from condition_review import condition_text
from evidence_check import Check
from evidence_scope import applicability, days, normal, target_present
from fare_policy import AUDIENCES, BOOK, CANCEL, CHANGE, DURATION, NOTICE, SELL, words
from request_review import SPLIT, WHY
from semantic_review import pair

RESERVE = r"book(?:ings?|ed)?|reserv(?:e|ing|ation[s]?|ed)|pre[ -]?book\w*"
ADVANCE = r"advance[d]?|ahead|prior|before|early|pre[ -]?book\w*"
DAY_OF = (r"walk[ -]?(?:ups?|ins?)|first come|on (?:the )?day|same[ -]day|on arrival|"
          r"from (?:the |your )?driver|when you (?:arrive|board)|at (?:the )?door")
OBLIGATION = r"must|need(?:s|ed)?|requir\w*|mandatory|compulsory|necessary|essential|have to|has to"
ADVICE = r"recommend\w*|advis\w*|encourag\w*|suggest\w*|prefer\w*|best to|ideally|strongly urge"
OPTIONAL = (r"without (?:a |an |any )?(?:prior |advance )?(?:reservations?|bookings?|pre[ -]?booking)|"
            r"no (?:advance |prior )?(?:reservations?|bookings?|pre[ -]?booking) (?:is |are )?"
            r"(?:required|needed|necessary|possible|accepted|taken|permitted|allowed)|"
            r"(?:bookings?|reservations?) (?:are |is )?(?:optional|not (?:required|possible|accepted|needed))")
SALES = r"tickets?|seats?|trips?|journeys?|fare|rides?|sailings?|transfers?|"+RESERVE
WEB = r"online|web(?:site)?|home ?page|internet|portal"
COUNTER = r"in person|counter|pier|kiosk|ticket (?:office|booth|desk)|terminal|station"
CHANNELS = (WEB, COUNTER, r"by phone|over the phone|calling|call|telephone", r"app|application", r"driver")
SPECIAL = AUDIENCES + (
    r"parking|car parks?|lots?", r"bicycles?|bikes?|cycles?", r"vehicles?|cars?|automobiles?|motorcycles?",
    r"animals?|dogs?|pets?", r"cabins?|rooms?|berths?|accommodation", r"food|meals?|dinners?",
    r"bags?|luggage|baggage", r"wheelchairs?|mobility aids?", r"passes|pass|members?|membership", r"seats?|seating",
)
REMEDY = r"contact|notify|let us know|get in touch|call|write to|speak to|email|message|visit|tell us"
STEP = r"select|choose|click|tap|enter|submit|fill|log[ -]?in|sign[ -]?in|send|provide|supply|go to"
DETAILS = r"details?|name|date|destination|route|journey|trip|departure|number|time|reference|payment|card"
FEE = r"fees?|surcharge\w*|penalt\w*|costs?|charged?|pay|price|refund\w*|money back"
TIME = r"when|what time|how (?:far|early|late|soon|long)|deadline|cut[ -]?off|how much notice"


def aligned(q, t):
    """Protect channel, audience and ticket-specific requests, even for negative answers."""
    for term in SPECIAL:
        if words(term, q) and not words(term, t):
            return False
    if words(r"return|round[ -]?trip|separately", q) and not words(r"return|round[ -]?trip|both ways", t):
        return False
    # A named fare product or service cannot be replaced by a general statement.
    for prefix in (r"\b([\w-]+) (?:scheme|pass|card)\b", r"\b(?:route|service|line|bus|train) (\d+[a-z]?)\b"):
        if any(v not in {"my", "a", "the", "your", "this"} and not words(re.escape(v), t)
               for v in re.findall(prefix, q)):
            return False
    if days(q) and not days(q) <= days(t):
        return False
    if not target_present(q, t) or applicability(condition_text(q), condition_text(t)).conflicts:
        return False
    return True


def answers(q, text):
    """Return a review label only when the passage provides the particular fact requested."""
    sentences = re.split(r"(?<=[.!?;])\s+|\s+(?:whereas|while)\s+", text)

    anchors = [v for v in SPECIAL if words(v, q)]

    def has(*needs, exclude=None):
        for sentence in sentences:
            if exclude and words(exclude, sentence):
                continue
            if all(words(p, sentence) for p in (*needs, *anchors)):
                return True
        return False

    other = CHANGE + "|" + CANCEL + r"|refund\w*|checking in|check[ -]?in|arriv\w*|luggage|accommodation"
    # If two acts form one purchase choice, a stated day-of sale resolves the choice.
    choice = (words(ADVANCE, q) and words(COUNTER + "|" + DAY_OF, q) and words(r"or", q))
    if (not words(RESERVE, q) or WHY.search(q) or q.count("?") > 1 or
            len([s for s in SPLIT.split(q) if s.strip()]) > 1 and not choice or
            words(r"how many|how much|how often|which|whose|why|what if .{0,30}(?:delay|miss)|"
                  r"vouchers?|promo\w*|what happens|wait(?:ing)? ?list|password", q)):
        return None

    asking_how = words(r"how|where", q) and not words(TIME, q)
    if words(r"how do i get|download|collect|redeem|display|confirm my|already|delay\w*|resell\w*|"
             r"for someone|for another|on behalf|extra|add an?|add my|special request\w*|upgrade\w*", q):
        return None
    if not choice and any(words(p, q) and not words(p, text) for p in CHANNELS):
        # A driver sale answers whether an online reservation is compulsory.
        if not (words(OBLIGATION, q) and words(WEB, q) and words(DAY_OF, text) and words("^no", text)):
            return None
    if words(r"mistake|error|incorrect|wrong|correct\w*", q):
        if not words(FEE+"|"+TIME, q) and has(REMEDY, r"fix|correct\w*|mistake|explain\w*|amend\w*"):
            return "how to correct a booking"
        return None
    if words(r"confirmation|received?|arrived?|missing", q):
        if (words(r"not|never|haven't|didn't|missing", q) and not words(TIME+"|"+FEE, q)
                and words(r"confirmation|e[ -]?mail", q)
                and has(r"check|look|search|open|log in", r"junk|spam|inbox|booking history|my (?:tickets|bookings)")):
            return "how to check for a missing confirmation"
        return None
    if words(r"register|sign up|create an? account", q):
        if not words(r"how|where|when|cost", q) and has(r"register|registration|sign up|account",
                OBLIGATION+r"|optional|guest", r"tickets?|book\w*|buy|purchas\w*"):
            return "account requirement"
        return None
    if words(FEE+r"|card|discount\w*|offer\w*|coupon\w*|free", q):
        if (words(r"discount\w*", q) and not words(r"how|where|when|what|if|apply|why|which|eligib\w*", q)
                and not words(r"card|code|coupon\w*|additional|extra|refund\w*", q)
                and has(r"(?:no|offer\w*|available|receive|get) .{0,26}discount\w*|"
                        r"special (?:fare|rate)s?|\d+\s*(?:%|percent|per cent) off")):
            return "discount availability"
        return None
    if words(CHANGE+"|"+CANCEL, q):
        action = CANCEL if words(CANCEL, q) else CHANGE
        if (words(TIME+r"|twice|same day|after|before|instead|deadline|mistake|miss\w*|if|unless|"
                  r"name|address|date|destination|details?|email|seat|passenger|location|pickup|payment", q)
                or words(CANCEL, q) and words(CHANGE, q)):
            return None
        if has(action, SALES, REMEDY+"|"+STEP, exclude=r"password|preferences?|newsletter|schedule changes?"):
            return "cancellation steps" if action == CANCEL else "steps for changing a reservation"
        if not asking_how and not words("what", q) and has(action, SALES, r"may|can|cannot|allowed|permitted|possible",
                                                            exclude=r"password|preferences?|schedule changes?"):
            return "cancellation policy" if action == CANCEL else "whether a reservation can be changed"
        return None

    if words(r"if|unless|miss\w*|without|eligible|document\w*|required to bring|proof|lost|find|status|valid\w*", q):
        return None
    if words(TIME, q):
        if words(r"arriv\w*|meet|depart\w*|pick[ -]?up|drop[ -]?off|boarding|duration|process|what time", q):
            return None
        if words(r"should|recommend\w*|advis\w*", q):
            if has(ADVICE, SELL, ADVANCE+r"|as soon as|last minute", exclude=other):
                return "recommended booking time"
        # A recommendation to book early does not establish a sales window.
        edge = r"up to|no more than|opens?|begin\w*|start\w*|earliest|as far as"
        if words(r"how late|deadline|until|cut[ -]?off|before|notice", q):
            edge = r"at least|minimum|prior|no later|latest|before|until|by"
        if has(SELL, DURATION, edge, ADVANCE+r"|opens?|until|cut[ -]?off",
               exclude=other+"|"+ADVICE+r"|valid\w*|expires?|hold|processing"):
            return "booking window"
        return None
    if words(r"how|where", q):
        if words(ADVANCE+r"|how do i know|check|show|view|print|access|already|reference|number", q):
            return None
        channel = WEB+"|"+COUNTER+"|"+REMEDY
        if has(SELL, channel, r"can|may|please|visit|call|buy|click|select|go to|available|made|^book|^reserve",
               exclude=other+r"|problem|help|issue|already|existing|unable|failure|polic\w*"):
            return "booking channel"
        if words(r"how", q) and (has(STEP, DETAILS) and has(r"confirm\w*|checkout|pay\w*|submit|buy|purchase|ticket")
                                 and not words(other+r"|already|existing|failed|unable", text)):
            return "booking steps"
        return None

    if words(r"separately", q):
        if words(r"^yes|^no", text) and has(STEP, r"departure|return|sailing") and words(r"return", text):
            return "how the return trip is booked"
        return None
    if words(OBLIGATION+"|"+ADVANCE, q) or choice:
        required = words(OBLIGATION, q)
        day_sale = has(DAY_OF, r"buy|purchas\w*|sell|sold|board|available|walk[ -]?(?:ups?|ins?)", SALES,
                       exclude=CANCEL+"|"+CHANGE)
        if choice and not (day_sale or has(COUNTER, SELL, ADVANCE, exclude=other)):
            return None
        if not required and (has(RESERVE, ADVANCE, r"available|allowed|possible|you can|you may", exclude=other)
                             or has(r"walk[ -]?(?:up|in)", r"only|exclusively")):
            return "advance booking availability"
        if required and has(OPTIONAL, exclude=CANCEL+"|"+CHANGE+r"|cannot|can't|not allowed|not able"):
            return "reservation requirement"
        if day_sale and required and not words(r"advance (?:tickets?|bookings?|reservations?) only|"
                                               r"pre[ -]?booked|booked (?:in advance|ahead)", text):
            return "availability without advance booking"
        requirement = (r"(?:advance[d]?|prior|pre)[ -]?(?:bookings?|reservations?) (?:are |is )?(?:not )?"
                       r"(?:required|essential|mandatory|compulsory|necessary|optional|not possible|recommended but not essential)|"
                       r"(?:must|need to|have to|required to) (?:pre[ -]?)?(?:book|reserve)|"
                       r"(?:book\w*|reserv\w*) (?:in advance|ahead) (?:is )?(?:required|essential|necessary|optional)")
        if has(requirement, ADVANCE, exclude=other):
            return "advance booking requirement"
        if words("^yes|^no", text) and has(RESERVE, ADVICE, ADVANCE, exclude=other):
            return "advance booking guidance"
    return None


def resolve(question, passage, cues, score):
    if not cues or not set(cues) <= {BOOK, NOTICE}:
        return None
    q, text = normal(question), normal(passage)
    if not aligned(q, text):
        return None
    fact = answers(q, text)
    if not fact:
        return None
    explicit = (fact == "reservation requirement" and words(OPTIONAL, text)
                or fact == "recommended booking time" and words(ADVICE, text)
                or fact == "discount availability" and words(r"\d+\s*(?:%|percent|per cent) off", text))
    if max(pair(score)) < 0 and not explicit:
        return None
    return fact


def expand(before, question, lines, scores):
    """Do not touch independent warnings, compare choices, saved citations or source visibility."""
    selected = before.scoped.original.selected
    if (not before.paired or len(selected) != 1 or len(lines) < 2 or before.compare is not None
            or before.scoped.prompts or before.scoped.preferred is not None):
        return before
    chosen, = selected
    cues = before.checks.missing + before.checks.outside
    fact = resolve(question, lines[chosen], cues, scores[chosen])
    if not fact:
        return before
    request = replace(before.request, kinds=(fact,), form=fact)
    return replace(before, request=request, matches={k: (fact,) if k == chosen else () for k in lines},
                   explained=before.explained + cues, paired=False,
                   checks=Check({k: v for k, v in before.checks.cues.items() if k not in cues}, (), ()))


def review(question, lines, selected, scores):
    return expand(detail_review.review(question, lines, selected, scores), question, lines, scores)
