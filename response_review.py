"""Read the transaction and its conditions separately. Retain every original source for human review."""
from dataclasses import replace
import re

import booking_review as booking
from condition_review import condition_text
from evidence_check import Check
import evidence_scope as scope
from evidence_scope import normal
from fare_policy import BOOK, CARD, CHANGE, CANCEL, NOTICE, PRICE, SELL, words
from request_review import SPLIT
from semantic_review import pair, MARGIN
from subject_review import topics

# Each axis describes alternatives, not synonyms. A statement that covers both
# branches stays ambiguous. A rejection can answer a question about permission.
AXES = {
    "payment method": (r"cash|coins?", r"debit|credit cards?|cards? only|card payments?|contactless"),
    "type of journey": (r"one[ -]way|single journey", r"round[ -]?trip|return journey|return ticket"),
    "type of vehicle": (r"private (?:transfer|ride|shuttle|vehicle)", r"shared (?:transfer|ride|shuttle|vehicle)"),
    "passenger or vehicle": (r"foot passengers?|walk[ -]on passengers?", r"vehicle tickets?|vehicle passengers?|motorists?"),
    "ticket stage": (r"before (?:booking|purchase|payment)", r"after (?:booking|purchase|payment)"),
    "arrival or departure": (r"arrivals?|arriv(?:es?|ing)", r"departure[s]?|depart(?:s|ing)?"),
}
LIMITS = (
    r"wheelchairs?|mobility aids?|walkers?|mobility scooters?|disabled|disabilities|accessible|step[ -]?free",
    r"service (?:animals?|dogs?)|assistance dogs?|guide dogs?", r"students?|pupils?|schoolchildren",
    r"residents?|locals? only", r"members? only|memberships?", r"groups?|parties|party of|charters?",
    r"elderly|seniors?|pensioners?", r"children|child|infants?|babies|kids?|minors?|unaccompanied",
    r"vehicles?|cars?|motorcycles?|motorists?", r"bicycles?|bikes?|cycles?", r"pets?|animals?|dogs?|cats?",
)
CHANNELS = (booking.WEB, r"by phone|over the phone|calling|telephone", r"app|application",
            r"by e[ -]?mail|via e[ -]?mail", r"cash", r"credit card\w*|debit card\w*|bank card\w*")
CONDITION = (r"if|unless|except|after|before|prior to|when|without|during|while|only|provided|as long as|"
             r"eligible|allowed|mandatory|permitted|required|restriction\w*|must|accompanied|in case of")
INCIDENTS = (r"miss\w*|late|delay\w*|traffic", CANCEL, r"lost|lose|left behind|forgot\w*", r"damage\w*|broken")
ON_SITE = (r"on[ -]board|on the (?:bus|train|boat|coach)|when (?:you )?(?:board|arrive|check in)|"
           r"on arrival|upon arrival|at (?:the )?(?:dock|pier|terminal|station|check[ -]?in|door)|from (?:the )?driver|on the day|at (?:the )?airport")
REMEDY = r"contact|call|visit|tell|email|telephone|notify|speak|report|submit|fill|go to|ask"
RESTRICTED = r"only|exclusively|restricted|except|eligible|limited to|reserved for"
FREE = r"free|no (?:extra )?(?:cost|charge|fee)|complimentary|at no cost|included"
FEE = r"fees?|surcharge\w*|additional charge\w*|extra cost\w*"
ANSWER = r"^yes|^no|^of course|allow\w*|must|accept\w*|you (?:can|may|will|need)|permitted|required|available"
TOPIC = {"accessibility", "children", "animals", "cycles", "baggage", "parking", "identification",
         "refunds", "cancellations", "changes", "payment", "seating", "discounts", "students", "senior passengers"}


def conflicts(q, text):
    """Compare explicit differences only. Missing information is a separate issue."""
    result = []
    for label, expressions in AXES.items():
        a, b = [tuple(i for i, pattern in enumerate(expressions) if words(pattern, s)) for s in (q, text)]
        if len(a) == len(b) == 1 and a != b:
            result.append(label)
    for label, pattern in (("service ID", scope.SERVICE), ("lift ID", scope.UNIT)):
        requested, given = set(pattern.findall(q)), set(pattern.findall(text))
        if requested and given and requested.isdisjoint(given):
            result.append(label)
    a, b = scope.days(q), scope.days(text)
    if a and b and a.isdisjoint(b):
        result.append("day of service")
    return tuple(result)


def condition_gap(question, passage, scores):
    """A condition gap asks for a check. It cannot certify a contradiction or a replacement."""
    a, b = pair(scores)
    if max(a, b) >= 0 or b > -MARGIN:
        return None
    q, text = normal(question), normal(passage)
    if (len(text.split()) < 5 or words(r"^yes|^no|^sure|^of course|^sorry|^certainly", text)
            or len([v for v in SPLIT.split(q) if v.strip()]) > 1):
        return None
    mismatch = conflicts(q, text)
    if mismatch and words(CONDITION, q) and words(RESTRICTED, text) and not words(r"^can|^do|^does|^is|^are", q):
        return "matching " + mismatch[0]
    # Require two different, explicit subjects. When the passage is very weak,
    # check the requested passenger or trip condition even without a better rival.
    if b > -2*MARGIN or words(r"what if|what happens|why|unless", q):
        return None
    asked, given = topics(q) & TOPIC, topics(text) & TOPIC
    # Generic references to a chair, payment, document or path can be incidental.
    specific = {"students", "senior passengers", "children", "animals", "cycles", "cancellations",
                "changes", "discounts", "refunds", "baggage", "parking"}
    if len(asked) == 1 and asked <= specific and given and not asked & given and words(CONDITION+"|with", q):
        if "discounts" in asked and (words(FREE, text) or re.search(r"[$£€]\s*\d|\d+\s*(?:dollars?|pounds?|euros?|usd|gbp|cad)", text)):
            return None
        return "a condition covering " + next(iter(asked))
    return None


def compatible(q, text):
    if (conflicts(q, text) or not scope.target_present(q, text)
            or scope.applicability(condition_text(q), condition_text(text)).conflicts):
        return False
    if (scope.days(text) and not scope.days(q)) or not scope.days(q) <= scope.days(text):
        return False
    for p in (scope.UNIT, scope.SERVICE, scope.CLOCK):
        if not {m[0] for m in p.finditer(q)} <= {m[0] for m in p.finditer(text)}:
            return False
    if not set(re.findall(r"\b\d+\b", q)) <= set(re.findall(r"\b\d+\b", text)):
        return False
    if any(words(p, q) and not words(p, text) for p in (*LIMITS, *CHANNELS, *INCIDENTS)):
        return False
    if any(words(p, text) and not words(p, q) for p in LIMITS) and words(RESTRICTED, text):
        return False
    for condition in (r"return|round[ -]?trip", r"express", r"airport", r"reserv\w* only", r"international",
                      r"before|prior to", r"after", r"without", r"weekends?", r"weekdays?", r"staff|employees?"):
        if words(condition, q) and not words(condition, text):
            return False
    if words(r"if|unless|during|without|provided|while", q) and not words(CONDITION, text):
        return False
    return True


def response(question, passage, scores):
    """The selected text must supply a response of the requested kind, independently of rank."""
    q, text = normal(question), normal(passage)
    nli, _ = pair(scores)
    # A specific product cannot be inferred from a generic sales instruction.
    named = re.findall(r"\b([\w-]+) (?:program(?:me)?|scheme|pass|package|card)\b", q)
    labels = re.findall(r"\b[A-Z][A-Z0-9]{2,}\b", question) if any(c.islower() for c in question) else []
    if (any(v not in {"a", "an", "the", "my", "your", "this", "by", "or"} and not words(re.escape(v), text)
            for v in named) or any(not words(v.casefold(), text) for v in labels)):
        return None
    if not compatible(q, text):
        return None
    # Specific sales instructions can answer a requirement without sharing its words.
    # This exception needs a point of sale, a transaction and a way to perform it in one sentence.
    onsite = any(words(ON_SITE, sentence) and words(r"pay|purchase|buy", sentence)
                 and words(r"you (?:can|may)|simply|just", sentence)
                 and words(r"tickets?|driver|staff|cash|card", sentence)
                 for sentence in re.split(r"(?<=[.!?;])\s+", text))
    if nli < 0 and not onsite:
        return None
    purchase_choice = words(r"advance|ahead", q) and words(SELL, q) and words("or", q) and words(ON_SITE, q)
    if (q.count("?") > 1 or len([s for s in SPLIT.split(q) if s.strip()]) > 1 and not purchase_choice
            or words(r"how many|how much|how long|what time|which date|who|unless|deadline|where is|"
                     r"how often|special request\w*|voucher\w*|coupon\w*|password|on behalf of", q)):
        return None
    sentences = re.split(r"(?<=[.!?;])\s+|\s+(?:whereas|but|however)\s+", text)

    def has(*parts):
        return any(all(words(p, s) for p in parts) for s in sentences)

    if ((words(CHANGE, q) and words(CANCEL, q)) or words(r"add[ -]?ons?|upgrades?|trailer\w*|multi\w*pass", q)):
        return None
    reason = words(r"why|reason", q)
    requires = words(booking.OBLIGATION, q)
    procedure = words(r"how|where", q)
    sale = words(SELL, q)
    if nli < 0 and (not sale or not requires or not words(r"advance|ahead|prior|before", q)
                    or words(r"print\w*|paper|account|confirmation|how|where|why|pay\w*|price|cost|fees?|"
                             r"refund\w*|discount\w*|cancel\w*|change\w*|details|passport|identification|someone", q)):
        return None
    if reason:
        if sale and has(r"because|so that|to (?:avoid|ensure|guarantee|secure|save)|allows? you|helps? us",
                        r"seats?|availability|space|save|secure|convenient|easier|discount\w*|ensure|time"):
            return "reason for advance purchase", (BOOK, NOTICE)
        return None
    if words(r"miss\w*|late|delay\w*|lost|damage\w*", q):
        if words(r"what|how|where", q) and has(REMEDY, r"staff|agent|customer|office|driver|desk|form|team|us"):
            if not words(r"refund\w*|compensat\w*|cost\w*|fee\w*|will|eligible", q):
                return "action after a disruption", (BOOK, "lost property")
        return None
    if words(r"refund\w*|money back", q):
        if not procedure and has(r"credit\w*|reimburs\w*|money back|original (?:payment|card)|non[ -]?refundable",
                                 r"you|customer\w*|passenger\w*|ticket\w*|payment|fare|amount"):
            return "how the fare is returned", (BOOK, "refund or payout")
        return None
    if words(FEE, q):
        if words(CHANGE+"|"+CANCEL, q):
            return None
        if not procedure and has(FEE, ANSWER+"|"+FREE+r"|appl\w*|charged") and not words(r"what|amount|when", q):
            return "fee policy", (BOOK, CARD)
        return None
    if words(r"print\w*|hard copy|paper ticket", q):
        if has(r"present|show|scan|provide|give", r"phone|screen|mobile|name|qr|digital|electronic",
               r"only|simply|just|enough|sufficient|instead|^no|either|or") and not words(r"and (?:a )?print\w*", text):
            return "alternative to printing", (BOOK,)
        return None
    if words(r"pay\w*|cash|cards?", q):
        if words(r"later|when|now|before|after", q):
            if has(r"pay\w*|charged?|due", r"upon|immediately|in full|at (?:the )?time|before|when|on board"):
                return "payment timing", (BOOK, CARD)
        elif has(r"accept\w*|pay\w*|use|take|only|purchase", r"cards?|cash|visa|mastercard|coins?|contactless|paypal"):
            return "accepted payment methods", (BOOK, CARD)
        return None
    if words(CHANGE+"|"+CANCEL, q):
        if not sale or not procedure:
            return None
        operation = CANCEL if words(CANCEL, q) else CHANGE
        if words(r"when|before|after|how far|price|cost|charge|possible|twice|same day", q):
            return None
        if has(operation, r"(?:please |you can |to |^)(?:contact|call|visit|tell|email|click|select|open|log in|manage)",
               SELL+r"|ticket\w*") and not words(r"disrupt\w*|tracking|cancel and rebook", text):
            return "steps for the requested amendment", (BOOK,)
        return None
    if words(r"pets?|dogs?|animals?|bicycles?|bikes?|luggage|bags?|food|drinks?", q):
        if not words(r"free|price|cost|how|where|when|size|weight|required|must|need|pay|book\w*|possible to|"
                     r"large|oversize\w*|extra|special|such as|e\.g|instead|checked|electric|folding", q):
            for item in (r"dogs?|pets?|animals?", r"bikes?|bicycles?", r"luggage|bags?|suitcases?", r"food|drinks?"):
                if words(item, q) and has(item, r"must be|kept|carried|stored|secure\w*|leash\w*|placed",
                                          r"lead|leash\w*|carrier|rack\w*|compartment|folded|sealed|under|container"):
                    if not words(r"except|only|exclud\w*|assistance|service (?:dogs?|animals?)|prohibited", text):
                        return "conditions for bringing this on board", ()
        return None
    if words(r"wheelchairs?|step[ -]?free|restricted mobility|disabilit\w*|accessible", q):
        if not procedure and has(r"boarding|board|vehicles?|accessible|wheelchairs?|access", r"ramp\w*|lift\w*|low floor|level boarding|steps only"):
            return "boarding equipment", ()
        return None
    if words(r"discount\w*|concession\w*", q):
        if words(r"free|college|university|pass|\w+pass|school|code|other|resident\w*", q):
            return None
        if not procedure and not words(r"amount|apply|code|percent|price|cost|when|if|how|where", q):
            if has(r"discount\w*|concession\w*", r"eligible|entitled|automatic\w*|offer\w*|do not|provide\w*"):
                return "availability of a reduction", (BOOK, PRICE)
        return None
    if (words(r"children|child|infants?|kids?", q) and words(r"fares?|pay|free|charges?|costs?", q)
            and not procedure and has(r"children|child|infants?|kids?", FREE, r"under|aged|years?|accompanied")
            and not words(r"paying adult|discount\w*|pass\w*|unaccompanied|seat\w*|age limit|tickets?", q)):
        return "age condition on a child fare", ()
    if not sale or words(r"register\w*|account|confirmed|status|valid\w*|contact|cancel\w*|rules?|check[ -]?in", q):
        return None
    if words(r"information|details|documents?", q):
        if has(r"provide|supply|enter|send|need|include", r"addresses|name|date|number|time|location|passport"):
            return "information to provide", (BOOK,)
        return None
    if words(r"someone else|another person|other passenger", q):
        if words(r"already|give|sell|transfer\w*|purchased|reserved|bought", q):
            return None
        if has(r"provide|enter(?:ing)?|use|send|give", r"passenger\w*|travell?er\w*|their", r"name|details|information"):
            return "details for a different passenger", (BOOK, "pass transfer rules")
        return None
    if words(r"how early|how far|how soon|when", q):
        if words(r"should|recommend\w*", q) and has(SELL, r"should|recommend\w*|advis\w*", r"early|ahead|as soon as"):
            return "recommended lead time", (NOTICE, BOOK)
        return None
    if requires or purchase_choice:
        if words(r"weekdays?|weekends?|private|charters?|groups?|members? only|only for", text) and not words(
                r"weekdays?|weekends?|private|charters?|groups?|members?", q):
            return None
        if words(r"only with|must (?:book|reserve)|(?:reservation|booking)\w* (?:is |are )?required|"
                 r"cannot|can't|unavailable|not available|sold out|no (?:sales|tickets|payment)|do not sell", text):
            return None
        if words(r"already|previously|pre[ -]?booked|booking in advance only|confirmation|non[ -]?refundable|"
                 r"cannot|unable|must reserve|advance sales only|must be booked|only if|only after|prepaid|no on[ -]?board|not permitted|not accepted|not sold|"
                 r"do not (?:sell|accept|offer)|don't (?:accept|sell)|must have|valid booking|prior reservation|reserved in advance|no cash|not allowed", text):
            return None
        if words(r"reservations?|booking\w*|pre[ -]?purchase", q) and not words(
                r"advance|ahead|prior|before|on[ -]board|walk[ -]?up", q) and not words(booking.RESERVE, text):
            return None
        if (onsite or has(ON_SITE, r"pay\w*|purchas\w*|tickets?|sold|buy|arrange|admission",
                r"can|may|simply|just|available|buy|pay|purchase|sold") or
                has(r"driver\w*|taxis?|seats?|tickets?", r"available|availability", ON_SITE) or
                has(ON_SITE, r"arrive|tell|ask|add|purchase|pay", r"tickets?|excursions?|tours?|staff") or
                has(r"walk[ -]?(?:ups?|ins?)", r"welcome|accepted|available|allowed")):
            return "option to arrange travel on arrival", (BOOK, NOTICE)
        if has(r"book\w*|reserv\w*", r"do not take|not (?:necessary|required|accepted)|optional|compulsory|mandatory"):
            return "reservation requirement", (BOOK, NOTICE)
        return None
    if words(r"transfer\w*|give|sell|advance|seat\w*|multiple|both|return|offers?|discount\w*|special", q):
        return None
    if procedure and words(booking.WEB, q) and not has(booking.STEP, r"enter|select|click|details|log in|date"):
        return None
    if procedure and has(SELL+r"|tickets?", r"click|choose|select|enter|log in|ticket counter|email us|call us"):
        if words(r"assistance|other passenger\w*|discount\w*|transfer\w*|special|already", q):
            return None
        return "where to arrange travel", (BOOK,)
    return None


def interpretation(q, texts, scores, chosen, prompted, compare, cues, conflicts_pending):
    if conflicts_pending or len(texts) < 2:
        return None, None
    t, s = texts[chosen], scores[chosen]
    if not prompted:
        gap = condition_gap(q, t, s)
        if gap:
            return "ask", gap
    found = response(q, t, s)
    if not found:
        return None, None
    reason, covered = found
    if not set(cues) <= set(covered):
        return None, None
    if prompted:
        if not cues and compare is None:
            return None, None
        if compare is not None and min(pair(s)) < 0:
            return None, None
    return "read", reason


def expand(before, question, lines, scores):
    ids = before.scoped.original.selected
    if len(ids) != 1:
        return before
    chosen, = ids
    checks = before.checks
    cues = checks.missing + checks.outside
    action, fact = interpretation(question, lines, scores, chosen, before.paired, before.compare,
                                  cues, before.scoped.prompts or before.scoped.preferred is not None)
    if action == "ask":
        return replace(before, checks=Check({**checks.cues, fact: ()}, (fact,), ()), paired=True)
    if action == "read":
        request = replace(before.request, kinds=(fact,), form=fact)
        return replace(before, request=request, matches={k: (fact,) if k == chosen else () for k in lines},
                       explained=before.explained + cues, compare=None, paired=False,
                       checks=Check({k: v for k, v in checks.cues.items() if k not in cues}, (), ()))
    return before


def review(question, lines, selected, scores):
    return expand(booking.review(question, lines, selected, scores), question, lines, scores)
