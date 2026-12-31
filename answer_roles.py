"""Bind a detail to what the editor needs to decide. English, local and advisory."""
from dataclasses import dataclass, replace
import re

import condition_review
from evidence_check import Check
from evidence_scope import applicability, days, normal, target_present
import request_review as facts


def words(pattern, text):
    return bool(re.search(r"\b(?:"+pattern+r")\b", text))


@dataclass(frozen=True)
class Role:
    kind: str
    name: str
    details: tuple


BOOK = "booking policy"
CLOCK = "time of day"
CARD = "payment by card"
COUNT = "capacity"
REFUND = "refund or payout"
PRICE = facts.PRICE

TICKET = r"tickets?|passes?|fares?"
RESERVE = r"book(?:ings?|ed)?|reserv(?:e|ations?)|pre[ -]?book\w*"
BUY = r"buy|purchas\w*|sell|sold|order\w*"
CHANNEL = r"apps?|online|on[ -]board|at .{0,26}(?:counter|office|machine|window|kiosk)|in person|by phone|website"
PROOF = r"qr|bar[ -]?code|e[ -]?tickets?|print\w*|digit\w*|confirmation|mobile|paper|screenshots?"
CASH = r"(?:pay|payments?|bill\w*|charg\w*)"
PRICE_WORD = r"prices?|costs?|fees?|fares?|rates?|surcharges?|charges?"
ADVANCE = r"advance\w*|ahead of time|beforehand|pre[ -]?book\w*"
AGE = r"child(?:ren)?|kids?|youth|infants?|bab(?:y|ies)|minors?|ages?"
N = r"(?:\(?\d+\)?|one|two|three|four|five|six|seven|eight|nine|ten|a|an)"
LIMIT = r"up to|no more than|at least|maximum|minimum|limit\w*|per (?:transaction|booking|person|order)"
YES_NO = r"(?:yes|no)(?=[,.!])"
SUBJECTS = (AGE, r"bikes?|bicycles?|cycles?", r"dogs?|pets?|animals?", r"cars?|vehicles?|automobiles?",
            r"luggage|baggage|bags?", r"students?", r"seniors?", r"wheelchairs?", r"strollers?|pushchairs?",
            r"refund\w*|reimburs\w*|money back|cancell?\w*|no[ -]?show\w*", r"parking|car park")


def role(q, request):
    """Distinguish a fact from a procedure, a threshold and a means of payment."""
    # Two ways of presenting the same proof are a single requirement.
    alternatives = words(r"print\w* .{0,52}or (?:can|may) .{0,18}show", q)
    if (request.multiple and not alternatives) or q.count("?") > 1:
        return None
    # For explanations, retain the first policy's causal test and two-model comparison.
    if facts.REASON in request.kinds or len(request.kinds) > 1:
        return None
    if words(r"how many|minimum|maximum number", q) and words(r"tickets?|passes?|people|persons?|passengers?|adults?|riders?", q):
        return Role(facts.REQUIRE, "quantity threshold", (COUNT,))
    if words(r"when|what time|how early|how long before", q) and words(r"arriv\w*|check[ -]?in|be (?:there|at)", q):
        return Role(facts.REQUIRE, "arrival lead time", (CLOCK,))
    if words(r"how|where", q) and words(r"find|look up|view|check|see|locate|get information", q) and words(
            r"times?|schedule\w*|timetables?", q):
        return Role("procedure", "schedule lookup", (CLOCK,))
    if words(r"credit cards?|debit cards?|pay (?:by|with) card", q) and words(r"accepted|can|take|use", q):
        return Role("procedure", "accepted cards", (CARD,))
    if words(r"individually|separate\w*|split|together", q) and words(CASH, q):
        return Role("procedure", "payment arrangement", (BOOK,))
    if words(PROOF, q) and words(r"print\w*|show|carry|display|scan\w*|present|bring", q) and (
            request.kinds == (facts.REQUIRE,) or words(r"can i (?:show|display|present|bring)|do i (?:print|show)", q)):
        return Role(facts.REQUIRE, "proof format", (BOOK,))
    if words(ADVANCE, q) and words(RESERVE+"|"+BUY, q) and request.kinds == (facts.REQUIRE,):
        return Role(facts.REQUIRE, "advance purchase", (BOOK,))
    if words(r"(?:(?:where|how) (?:do|can|should|would)|can|may) .{0,24}(?:"+RESERVE+"|"+BUY+")", q) and (
            words(CHANNEL, q) or words(r"where|how", q)):
        return Role("procedure", "purchase channel", (BOOK,))
    if words(r"refund\w*|money back|reimburs\w*", q) and not words(r"when|how|where|why", q):
        return Role(facts.COST, "refund policy", (REFUND,))
    if words(r"same (?:price|fare|cost|rate)|(?:price|cost|fare)s? (?:the )?same", q):
        return Role(facts.COST, "price comparison", (PRICE,))
    if request.kinds == (facts.COST,) or words(r"(?:is there|do .{1,20} pay) (?:a |an )?(?:fare|charge|fee)", q):
        return Role(facts.COST, "amount" if request.amount else "fee policy", (PRICE,))
    if request.kinds == (facts.REQUIRE,):
        return Role(facts.REQUIRE, "prerequisite", ())
    return None


def evidence(q, t, name, original):
    """Require positive, localized evidence. A category match alone never approves a passage."""
    if name == "quantity threshold":
        units = r"tickets?|passes?" if words(r"tickets?|passes?", q) else r"persons?|people|adults?|passengers?|riders?|members?"
        if words(r"at least|minimum|qualify", q) and not words(r"at least|minimum|or more", t):
            return False
        return words(N+r"\s+(?:"+units+r")", t) and words(LIMIT+r"|or more", t)
    if name == "arrival lead time":
        return (not words(r"opens?|closes?|first|last|latest|earliest", q)
                and words(N+r" (?:minutes?|hours?|mins?|hrs?) (?:in advance|before|prior|ahead|early)", t))
    if name == "schedule lookup":
        return words(r"schedules?|timetables?|departure times?", t) and words(r"page|website|app|visit|consult|click|select|online|planner", t)
    if name == "accepted cards":
        if words(r"debit|prepaid", q) and not words(r"debit|prepaid", t):
            return False
        return words(r"accept\w*|use\w*|take\w*|pay", t) and words(r"visa|master[ -]?card|amex|american express|discover", t)
    if name == "payment arrangement":
        return words(r"one payment|single payment|split|individually|separate\w*|pay together", t)
    if name == "proof format":
        return words(r"print\w*|digit\w*|mobile|paper|screenshots?", t) and words(
            r"qr|bar[ -]?code|tickets?|passes?|e[ -]?tickets?|confirmation|receipt", t)
    if name == "advance purchase":
        return words(ADVANCE, t) and words(RESERVE+"|"+BUY+r"|sales?|tickets?", t) and bool(facts.RULE.search(t))
    if name == "purchase channel":
        # A channel for cancellations or enquiries does not establish a sales channel.
        return (words(r"ticket(?:ing|s?) (?:office|counter|sales|window|machine|is located)", t)
                or any(words(CHANNEL, sentence) and words(BUY+r"|book|booking|reserve", sentence)
                       and not words(r"cancel\w*|chang\w*|refund\w*|notif\w*|contact|complaint\w*", sentence)
                       for sentence in re.split(r"[.;!?]", t)))
    if name == "refund policy":
        return words(r"refund\w*|reimburs\w*|money back|non[ -]?refundable|(?:charged|pay) (?:the )?full (?:amount|fare|price)|all sales (?:are )?final", t)
    if name == "price comparison":
        return words(PRICE_WORD+r"|pricing", t) and words(YES_NO+r"|equal|same|different|identical", t)
    if name == "fee policy":
        return (facts.COST in original or words(r"no (?:additional |extra )?(?:charge|fee|fare)|free of charge", t)
                or (words(PRICE_WORD, t) and (words(YES_NO, t) or bool(facts.CURRENCY.search(t)))))
    if name == "amount":
        return facts.COST in original
    if name == "prerequisite":
        if words(RESERVE, q) and not words(RESERVE, t) and not words(YES_NO, t):
            return False
        if words(r"visit|go to|stop at|report to", q):
            return words(r"visit|go to|stop at|report to|proceed|straight to|directly to", t) and words(YES_NO, t)
        return facts.REQUIRE in original or (words(YES_NO, t) and words(TICKET, t)
                                             and words(TICKET+"|"+RESERVE, q))
    return False


def fits(question, text, target, original):
    if applicability(condition_review.condition_text(question), condition_review.condition_text(text)).conflicts:
        return False
    q, t = normal(question), normal(text)
    if days(q) and days(t) and days(q).isdisjoint(days(t)):
        return False
    if not target_present(q, t):
        return False
    # A specific product/provider in a purchase question must also appear in the evidence.
    if target.name == "purchase channel":
        # A payment app is a channel, not the operator. Explicit in-person policies may exclude the app.
        product = re.search(r"\b(?:purchase|buy|order|book|reserve)\s+(.{1,48}?)\s+(?:tickets?|passes?)\b", question, re.I)
        if product:
            names = re.findall(r"\b[A-Z][A-Za-z]{2,}\b", product[1])
            if any(not words(re.escape(token.casefold()), t) for token in names):
                return False
    if any(words(subject, q) and not words(subject, t) for subject in SUBJECTS):
        return False
    if target.name in ("amount", "fee policy"):
        for sentence in re.split(r"(?<=[.!?;])\s+", t):
            if any(words(subject, q) and not words(subject, sentence) for subject in SUBJECTS):
                continue
            if days(q) and days(sentence) and days(q).isdisjoint(days(sentence)):
                continue
            if evidence(q, sentence, target.name, facts.evidence(question, sentence, facts.classify(q))):
                return True
        return False
    return evidence(q, t, target.name, original)


def review(question, lines, selected, scores):
    before = facts.review(question, lines, selected, scores)
    selected = before.scoped.original.selected
    target = role(normal(question), before.request)
    if target is None:
        return before
    matched = tuple(k for k, text in lines.items() if fits(question, text, target, before.matches.get(k, ())))
    supported = bool(set(selected).intersection(matched))
    checks = before.checks
    resolved = set(target.details) if supported else set()
    explained = tuple(label for label in checks.missing + checks.outside if label in resolved)
    if explained:
        checks = Check({k: v for k, v in checks.cues.items() if k not in explained},
                       tuple(k for k in checks.missing if k not in resolved),
                       tuple(k for k in checks.outside if k not in resolved))
    compare = before.compare
    scope = before.scoped
    if supported and not scope.prompts and scope.preferred is None and compare not in matched:
        compare = None
    if (not supported and len(matched) == 1 and compare is None and not checks.missing
            and not scope.prompts and not checks.outside):
        compare, = matched
    visible = before.visible
    if compare is not None and compare not in visible:
        visible += (compare,)
    paired = bool(checks.missing or checks.outside or scope.prompts or compare is not None)
    if not supported or scope.preferred is not None or len(matched) > 1:
        paired = paired or before.paired
    request = replace(before.request, kinds=(target.kind,), form=target.name)
    matches = {k: (target.kind,) if k in matched else () for k in lines}
    return replace(before, request=request, matches=matches, checks=checks, explained=before.explained+explained,
                   compare=compare, visible=visible, paired=paired)


def challenge(q, proposed, alternate, x, y):
    baseline = condition_review.challenge(q, proposed, alternate, x, y)[1]
    result = review(q, {"p": proposed, "a": alternate}, ["p"], {"p": x, "a": y})
    return baseline, result.paired
