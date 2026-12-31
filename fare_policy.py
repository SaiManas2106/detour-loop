"""Check which fare or booking fact a passage addresses. Never interpret a cue as travel advice."""
from dataclasses import dataclass, replace
import re

import answer_roles as previous
from answer_roles import BOOK, CARD, PRICE, words
from condition_review import condition_text
from evidence_check import Check
from evidence_scope import applicability, days, normal, target_present
from request_review import CURRENCY, WHY
from semantic_review import preference

NOTICE = "advance notice"
DISCOUNT = r"discount\w*|concession\w*|\d+\s*(?:%|percent|per cent) off|(?:half|reduced|lower|special|discounted)[ -](?:price|fare|rate|ticket|pass)s?|save (?:money|\d+)|promotions?"
ELIGIBLE = r"eligib\w*|qualif\w*|entitled|available (?:for|to)|who can|restricted to|only for|must be"
INCLUDED = r"includ\w*|exclud\w*|cover(?:s|ed)?|part of|comes? with|bundled|built[ -]in"
SEPARATE = r"(?:sold|charged|purchased|paid|pay) separately|(?:extra|additional|separate) (?:fee|cost|charge|ticket)|at no (?:extra |additional )?(?:cost|charge)"
SELL = r"book(?:ings?|ed)?|reserv(?:e|ing|ation[s]?|ed)|pre[ -]?book\w*|purchas\w*|buy|tickets? (?:sales?|released)|sold|go on sale"
TIMING = r"how (?:far|early|late|long|many (?:days?|hours?|weeks?|months?|minutes?|time)|much notice)|when|deadline|cut[ -]?off|what time"
ADVANCE = r"advance\w*|ahead|before|prior|until|at least|in (?:the )?future|early|later|up to|ahead of time"
DURATION = r"(?:\d+|an?|one|two|three|four|five|six|seven|eight|nine|ten|half)(?:[ -]+(?:working |business )?)(?:mins?|minutes?|hours?|days?|weeks?|months?|years?)"
CHANGE = r"chang(?:e[ds]?|ing)|amend\w*|modify|modif\w*|alter(?:ed|ation)?|rebook\w*|reschedul\w*"
CANCEL = r"cancel\w*|void\w*"
CONTACT = r"(?:contact|call|talk to|tell|email|write to|speak to|notify) (?:us|our|the|your|customer|a)|please (?:call|contact|email)"
CHANNEL = r"online|website|app|phone|call|contact|e[ -]?mail|visit|counter|agent|office|in person|on[ -]?board|driver"
RULE = r"(?:do|does) not|don't|cannot|can't|will not|not (?:able|available|possible|permitted)|you (?:can|may|must|need)|must|only|requires?|required|permitted|allowed|available|eligible|qualif\w*|offer\w*|entitled"
QUALIFIER = r"ages?|aged|years? old|older|younger|under|over|or (?:above|below)|income|residen\w*"
CREDENTIAL = r"identification|id|passport|proof|certificate|evidence|documentation|licen[cs]e"
APPLY = r"(?:how|where) .{0,35}(?:apply|application|enrol\w*|register|obtain|get|claim|use|redeem)"
AMOUNT = r"how much(?! (?:advance notice|notice|time|earlier|later|luggage))|what percentage|what amount|how big|how large|(?:value|amount|size|percentage) of|how many (?:dollars|pounds|euros)|what .{0,45}(?:will i pay|does it cost)"
NUMBER = r"\d+(?:[.,]\d+)?\s*(?:%|percent|per cent)|half[ -](?:price|fare|off)|two for one"
AUDIENCES = (
    r"child(?:ren)?|kids?|junior\w*|minors?|infants?|bab(?:y|ies)|youth\w*",
    r"student\w*|pupils?|schoolchildren|college|university",
    r"senior\w*|pensioners?|older (?:adults?|people|persons?)|elderly|retirees?",
    r"disab\w*|impair\w*|special needs|reduced mobility|wheelchairs?",
    r"veterans?|military|armed forces|service members?",
    r"carers?|assistants?|attendants?|companions?|caregivers?",
    r"groups?|parties|party of", r"residents?|residency|locals?",
    r"low[ -]income|income[ -]based|means[ -]tested|income limit",
)
ITEMS = (
    r"ferr(?:y|ies)|boat\w*|crossings?", r"insur\w*|protection", r"luggage|baggage|bags?|suitcases?",
    r"bicycles?|cycles?|bikes?", r"cars?|vehicles?", r"parks?|parking", r"transfers?|connections?",
    r"meals?|food|breakfast|dinner|lunch", r"lounges?", r"seats?|seating", r"pets?|dogs?|animals?",
    r"cabins?|rooms?|berths?", r"fees?|surcharges?", r"tolls?", r"tax(?:es)?|vat", r"wi[ -]?fi|internet", r"admission|entry", r"shuttles?", r"return|round[ -]?trip",
)


@dataclass(frozen=True)
class Policy:
    fact: str
    resolves: tuple
    anchors: tuple = ()


def classify(q):
    """Describe the information sought. Leave unrelated and compound requests to the existing checks."""
    q = normal(q)
    if WHY.search(q) or q.count("?") > 1 or re.search(
            r"\b(?:and|or|also|plus)[ ,]+(?:how|which|who|when|where|why|what|do|does|can|must|is|are|will)\b", q):
        return None
    audience = tuple(p for p in AUDIENCES if words(p, q))
    items = tuple(p for p in ITEMS if words(p, q))
    discount = words(DISCOUNT, q)
    booking = words(SELL, q)
    if words(AMOUNT, q) or (discount and words(r"what (?:is|are) (?:the |my )?(?:\w+ ){0,2}discount", q)):
        if words(r"eligib\w*|requirements?|rules?|conditions?", q):
            return Policy("eligibility", (PRICE,), audience)
        return Policy("discount amount", (PRICE,), audience) if discount else None
    if words(r"how many (?:people|passengers?|adults?|riders?|tickets?)|how (?:big|wide|tall)|group of \d+", q):
        return None
    if words(INCLUDED, q) and words(r"pass(?:es)?|tickets?|fare\w*|price\w*|cost\w*|trip|rate|charge|include[ds]?", q):
        return Policy("fare inclusion", (PRICE,), audience + items)
    if discount or words(r"eligib\w*|qualif\w*|entitled", q):
        if words(r"when|how long|expire\w*|where can i (?:ride|travel)|valid (?:until|on)|what time", q):
            return None
        if words(r"documents?|paperwork|proof|identification|id|evidence|bring|show|provide|submit", q):
            return Policy("required proof", (PRICE,), audience)
        if words(APPLY, q):
            return Policy("claim process", (PRICE,), audience)
        if words(r"who|eligib\w*|qualif\w*|entitled|how old|minimum age|what age", q):
            return Policy("eligibility", (PRICE,), audience)
        if discount and not words(r"pay|costs? .{0,16}after|change|refund\w*|expired|renew\w*", q):
            return Policy("discount availability", (PRICE,), audience)
    if not booking:
        return None
    if words(r"without (?:my |an? )?(?:debit |credit |payment )?card|(?:no|don't have|do not have|haven't got) (?:a |my )?(?:debit |credit |payment )?card", q):
        return Policy("payment alternative", (CARD, BOOK))
    # A conditional about an earlier purchase may introduce a different action.
    focus = re.split(r"[.,]\s+(?=(?:can|could|may|do|does|will|must|where|when|how|what|is|are)\b)", q)[-1]
    change, cancel = words(CHANGE, focus), words(CANCEL, focus)
    if change and cancel:
        return None
    if re.match(r"(?:how|when|what time)\b", focus) and words(TIMING, focus):
        if change or cancel or words(r"arriv\w*|departure times?|opening|close[sd]? at|valid|lasts?|refund\w*", q):
            return None
        return Policy("booking window", (BOOK, NOTICE), items)
    if words(r"refund\w*|money back|charges?|fees?|deposit\w*", q):
        return None
    if words(r"mistake\w*|incorrect|wrong|error\w*|typo\w*", q):
        return Policy("booking correction", (BOOK,))
    if change or cancel:
        return Policy("amendment" if change else "cancellation", (BOOK,))
    if words(r"(?:reservation|booking|confirmation|reference) (?:number|code|reference)", q):
        return Policy("booking reference", (BOOK,))
    if words(r"without (?:a |an? )?(?:reservation|booking|ticket)|(?:haven't|have not|did not|didn't) (?:made a |make a |pre[ -]?)?(?:book\w*|reserv\w*)|walk[ -]?up", q):
        return Policy("walk-up conditions", (BOOK,), items)
    if not words(SELL, focus):
        return None
    if words(r"can|may|possible|must|mandatory|need|require\w*|necessary|compulsory", focus) and not words(
            r"print\w*|show|collect|bring|purchase confirmation|receipt|proof|check[ -]?in|what|which|where|how", q):
        return Policy("booking conditions", (BOOK,), items)
    return None


def relevant(text, policy):
    return all(words(anchor, text) for anchor in policy.anchors)


def inclusion(policy, q, t):
    # Identify the object of inclusion. "The pass includes dinner" says nothing about a cabin.
    objects = tuple(p for p in policy.anchors if p in ITEMS)
    if not objects:
        return words(r"what (?:is|does|do|are)|what's", q) and words(INCLUDED, t)
    for predicate in re.finditer(r"\b(?:"+INCLUDED+"|"+SEPARATE+r"|(?:do not|don't|does not) (?:offer|provide))\b", t):
        passive = predicate[0] in ("included", "covered", "excluded", "part of")
        subject = t[:predicate.start()] if passive else t[predicate.end():]
        if all(words(p, subject) for p in objects):
            return True
        if not passive and words(SEPARATE, predicate[0]) and all(words(p, t[:predicate.start()]) for p in objects):
            return True
    return False


def supports(policy, q, t):
    kind = policy.fact
    if kind == "fare inclusion":
        return inclusion(policy, q, t)
    if kind == "discount amount":
        return words(DISCOUNT, t) and bool(CURRENCY.search(t) or re.search(NUMBER, t))
    if kind == "discount availability":
        return (words(DISCOUNT, t) and (bool(policy.anchors) or words(RULE+r"|no|yes|current offers", t))
                or (bool(policy.anchors) and words(r"(?:ride|travel|go|sail) (?:for )?free|(?:no|not have a) (?:separate|concession) fare", t)))
    if kind == "eligibility":
        if words(DISCOUNT, q) and not words(DISCOUNT, t) and not words(QUALIFIER+"|"+CREDENTIAL+r"|fares?|pass(?:es)?|tickets?|travel|ride|transportation", t):
            return False
        if words(r"how old|minimum age|what age|\d+", q) and not words(r"\d{1,3}", t):
            return False
        return (words(ELIGIBLE+"|"+DISCOUNT+r"|(?:can|may) (?:apply|travel|ride)|open to", t) and
                (any(words(a, t) for a in AUDIENCES) or words(QUALIFIER+"|"+CREDENTIAL, t)))
    if kind == "required proof":
        return words(CREDENTIAL, t) and words(RULE+r"|bring|show|present|supply|provide|submit|upload|accepted", t)
    if kind == "claim process":
        return words(r"apply|submit|complete|fill out|visit|show|present|enter|select|register|enrol\w*|upload", t) and words(
            DISCOUNT+"|"+CREDENTIAL+r"|application\w*|forms?|code", t)
    if kind == "payment alternative":
        return words(r"cash|money order|bank transfer|pay in person|cheque|(?:credit |payment )?cards? only|card is required", t) and words(
            RULE+"|"+CHANNEL+r"|pay|accept\w*|yes|no", t)
    if kind == "booking window":
        if words(r"arriv\w*|check[ -]?in|journey time|boarding time|refund\w*|cancel\w*", t):
            return False
        return words(SELL+r"|released|open\w*|sales?|available", t) and (
            (words(DURATION, t) and words(ADVANCE+"|"+SELL+r"|release\w*", t))
            or words(r"any (?:time|day)|anytime|up (?:until|to) departure|same[ -]day|day of (?:travel|departure)|no advance|no notice", t))
    if kind == "booking correction":
        return words(CHANGE+r"|correct\w*|rectif\w*|mistakes?|problems?|errors?|help|assist\w*", t) and words(
            CONTACT+"|"+CHANNEL+"|"+RULE, t)
    if kind in ("amendment", "cancellation"):
        action = CHANGE if kind == "amendment" else CANCEL
        return words(action, t) and words(CHANNEL+"|"+RULE+r"|not possible|manage|select|click|log in", t)
    if kind == "booking reference":
        return words(r"(?:booking|reservation|confirmation|reference) (?:number|code|reference)", t) and words(
            r"find|located|shown|sent|email|unique|printed|digits?", t)
    if kind == "walk-up conditions":
        return words(r"walk[ -]?up|without (?:a |an? )?(?:reservation|booking|ticket)|vacant seats?|subject to availability|space available|pay .{0,14}driver|on[ -]?board|booking only|required", t)
    if kind == "booking conditions":
        if words(CHANGE+"|"+CANCEL+r"|refund\w*|confirmation (?:number|email)", t):
            return False
        if words(r"require\w*|need|must|necessary|compulsory|obligatory", q) and not words(
                r"require\w*|need|must|necessary|compulsory|obligatory|optional|recommend\w*|without|first come|not needed|do not have to", t):
            return False
        if words(r"online|on the (?:web|website)|through .{0,30}app", q) and not words(CHANNEL, t):
            return False
        if words(r"advance|ahead|beforehand", q) and not words(r"advance\w*|pre[ -]?book\w*|beforehand|ahead|in person only", t):
            return False
        return words(SELL, t) and words(RULE+r"|not necessary|need not|first come|without|yes|no", t)
    return False


def fits(question, text, policy):
    if not target_present(question, text) or applicability(condition_text(question), condition_text(text)).conflicts:
        return False
    q, t = normal(question), normal(text)
    for period in ("today", "tomorrow", "tonight", "this afternoon"):
        if words(period, q) and not words(period+"|every day|daily", t):
            return False
    # Bind the requested rider and item to a single statement. Never borrow another rider's price.
    for sentence in re.split(r"(?<=[.!?;])\s+|\s+(?:whereas|but|however)\s+", t):
        if not sentence:
            continue
        if days(q) and days(sentence) and days(q).isdisjoint(days(sentence)):
            continue
        if relevant(sentence, policy) and supports(policy, q, sentence):
            return True
    return False


def review(question, lines, selected, scores):
    prior = previous.review(question, lines, selected, scores)
    policy = classify(question)
    if policy is None:
        return prior
    matched = tuple(k for k, text in lines.items() if fits(question, text, policy))
    chosen = prior.scoped.original.selected
    supported = bool(set(chosen).intersection(matched))
    checks = prior.checks
    # Only replace an incidental keyword test. Do not waive an independent model challenge.
    competing = any(preference(scores[i], scores[j]) == "second" for i in chosen for j in lines if j not in chosen)
    retire = tuple(k for k in checks.missing + checks.outside
                   if supported and not competing and k in policy.resolves)
    if retire:
        checks = Check({k: v for k, v in checks.cues.items() if k not in retire},
                       tuple(k for k in checks.missing if k not in retire),
                       tuple(k for k in checks.outside if k not in retire))
    compare, visible = prior.compare, prior.visible
    if (not supported and len(matched) == 1 and not prior.scoped.prompts
            and prior.scoped.preferred is None and compare in (None, matched[0])
            and not any(preference(scores[i], scores[matched[0]]) == "first" for i in chosen)):
        # Point to the one line with the missing policy cue. The editor must still check it.
        found = tuple(k for k in checks.missing if k in policy.resolves)
        if found:
            checks = Check({**checks.cues, **dict.fromkeys(found, matched)},
                           tuple(k for k in checks.missing if k not in found), checks.outside + found)
        if checks.action == "review":
            compare, = matched
        if (found or compare is not None) and matched[0] not in visible:
            visible += matched
    paired = bool((prior.paired and not retire) or checks.missing or checks.outside
                  or compare is not None or prior.scoped.prompts)
    request = replace(prior.request, kinds=(policy.fact,), form=policy.fact)
    return replace(prior, request=request, matches={k: request.kinds if k in matched else () for k in lines},
                   explained=prior.explained+retire, checks=checks, compare=compare, visible=visible, paired=paired)
