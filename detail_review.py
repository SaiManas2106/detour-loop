"""Retire an incidental detail only with evidence for the actual request and strong model agreement."""
from dataclasses import replace
import re

import answer_roles as original
import fare_policy as fares
from condition_review import condition_text
from evidence_check import Check
from evidence_scope import applicability, days, normal, target_present
from fare_guard import bound, QUALIFIERS
from fare_policy import words, PRICE, BOOK, NOTICE
from request_review import WHY, SPLIT
from semantic_review import stronger

REFUND = original.REFUND
EXPIRY = "expiry or validity period"
TRANSFER = "pass transfer rules"
CODE = r"(?:discount|concession|promo(?:tional)?|access|voucher|coupon|offer|redemption)[ -]codes?"
FIND = r"locate|find|see|look up|view|shown?|displayed|located|where is|where's"
REDEEM = r"enter|input|paste|apply|use|redeem|type"
PROOF = r"documentation|documents?|id|proof|evidence|certificate|identification|paperwork"
ACTION = r"upload|show|provide|bring|present|supply|submit|attach|include|need|must|require\w*"
WINDOW = r"when|what time|how (?:long|early|late|soon|far)|deadline|cut[ -]?off|how many (?:hours|days|minutes)"
CREDIT = r"(?:credit(?:ed)?|return(?:ed)?|added) (?:back )?(?:to|on|into) (?:the |your )?(?:account|pass|card|balance)|(?:receive|get|issued) (?:a )?(?:full |travel )?credit"
FREQUENCY = r"daily|nightly|hourly|weekly|every (?:day|night|morning|evening)|each (?:day|night|morning|evening)|(?:once|twice|\d+|\w+ times) (?:a|per|each) (?:day|week|month|year)"
CODE_PLACE = r"(?:under|next to|beside|below|above|labelled|labeled|marked|in the (?:section|tab|menu)) .{1,55}|(?:tab|menu|section|page|field|box) (?:called|named|labelled|labeled) .{1,40}|(?:open|select|click|visit|go to) .{1,32}(?:tab|menu|section|page)"
HANDOFF = r"on behalf of|for (?:another person|someone else|a friend|another passenger)"
TRAVELER = r"(?:their|travell?er's|passenger(?:'s)?|other person.s) (?:name|information|details)|(?:name|details|information) (?:of|for) (?:the )?(?:person|passenger|travell?er)"


def sentence_matches(q, text, *needs):
    """Keep the audience, object, action and evidence within one statement."""
    anchors = [pattern for pattern in QUALIFIERS if words(pattern, q)]
    for clause in re.split(r"(?<=[.!?;])\s+|\s+(?:whereas|but|however|while)\s+", text):
        if days(q) and days(clause) and days(q).isdisjoint(days(clause)):
            continue
        if all(words(p, clause) for p in (*anchors, *needs)):
            return True
    return False


def booking_steps(q, t):
    # A sales channel alone doesn't describe how to make a booking.
    if not words(r"how", q) or not words(fares.SELL, q):
        return False
    if words(fares.CANCEL+"|"+fares.CHANGE+r"|refund\w*|correct\w*|mistakes?|how much|how many|"+WINDOW, q):
        return False
    return sentence_matches(q, t, r"choose|select|log in|click|visit|go to|call|send|enter",
                            r"book|buy|purchase|reserve|confirm|pay|submit|fill|add|enter (?:the |your )?(?:date|details)")


def restricted(q, t, fact):
    # A different product or passenger can occur in the very same sentence as the benefit.
    if fact.fact == "fare inclusion":
        other = r"(?:package|voucher|bundle|meal plan|membership|upgrade|add[ -]?on)s?"
        if words(other, t) and not words(other, q):
            return True
    if fact.fact in ("amendment", "cancellation", "booking correction"):
        if not words(fares.SELL+r"|tickets?|it|your trip|your journey|cancel online (?:from|in|via) (?:your|the) account", t):
            return True
        if words(r"seats?|meals?|password|preferences?|newsletter", t) and not words(
                r"seats?|meals?|password|preferences?|newsletter", q):
            return True
    if fact.fact in ("discount availability", "eligibility", "required proof", "claim process"):
        for statement in re.split(r"(?<=[.!?;])\s+|\s+(?:whereas|while|but)\s+", t):
            if not statement.strip() or any(words(p, statement) and not words(p, q) for p in fares.AUDIENCES):
                continue
            if fares.fits(q, statement, fact) and bound(q, statement, fact):
                return False
        return True
    return False


def supported(question, passage, pending):
    """Return a descriptive fact only when it accounts for every pending cue."""
    q, t = normal(question), normal(passage)
    if (q.count("?") > 1 or len([v for v in SPLIT.split(q) if v.strip()]) > 1
            or WHY.search(q) or not target_present(question, passage)
            or applicability(condition_text(question), condition_text(passage)).conflicts
            or days(q) and days(t) and days(q).isdisjoint(days(t))):
        return None
    if words(fares.AMOUNT + r"|how many|costs?\?|price difference|what (?:is|are) .{0,32}(?:fee|price|discount|charge)s?", q):
        return None
    if pending <= {BOOK, NOTICE} and words(fares.SELL, q) and not words(WINDOW, q):
        if (words(r"need|require\w*|must|compulsory|mandatory|necessary", q)
                and sentence_matches(q, t, r"advance|ahead|prior|pre[ -]?book\w*|in advance",
                                     fares.SELL, r"require\w*|must|not necessary|need\w*|mandatory|optional")):
            return "advance booking requirement"
        if pending == {BOOK} and booking_steps(q, t):
            return "booking steps"
    if pending == {PRICE} and words(CODE, q):
        # A portal link or a sign-up procedure is insufficient for a location question.
        if words(WINDOW + r"|expire\w*|valid\w*|share|transfer\w*|multiple|several|more than", q):
            return None
        if words(FIND, q) and words(r"where|how", q):
            if sentence_matches(q, t, CODE, CODE_PLACE):
                return "code location"
        elif words(REDEEM, q) and words(r"how|where", q):
            if sentence_matches(q, t, CODE, r"enter|input|paste|type|scan|redeem",
                                r"field|box|checkout|check[ -]out|payment page|ticket machine|app|website"):
                return "code redemption"
        return None
    if pending == {PRICE} and words(PROOF, q):
        if sentence_matches(q, t, ACTION, r"passport|identification|id|licen[cs]e|certificate|student card|benefit letter"):
            return "required proof"
        return None
    if pending <= {BOOK, TRANSFER} and words(HANDOFF, q) and words(fares.SELL, q):
        if words(r"share|transfer\w*|give away|already", q):
            return None
        if words(r"^yes\b|you can|you may", t) and words(TRAVELER, t):
            return "purchasing for another passenger"
        return None
    if pending <= {REFUND, BOOK} and words(fares.CANCEL, q) and words(r"refund\w*|money back", q):
        if not words(WINDOW, q) and sentence_matches(q, t, fares.CANCEL, CREDIT):
            return "credit after cancellation"
        return None
    if pending == {EXPIRY} and words(r"expire\w*|valid", q):
        if sentence_matches(q, t, r"valid|expire\w*|good for", r"same day|the day|end of|until|midnight|"+fares.DURATION):
            return "validity period"
        return None
    if pending == {"service frequency"} and words(r"how often", q):
        activity = next((p for p in (r"clean\w*", r"chang\w*", r"operat\w*|runs?|leaves?|departs?") if words(p, q)), None)
        if activity and sentence_matches(q, t, activity, FREQUENCY):
            return "frequency of the requested activity"
        return None

    fact = fares.classify(question)
    if not fact or not pending <= set(fact.resolves) or fact.fact == "discount amount":
        return None
    # Distinguish the action from the fare product. A mention of a benefit is not a procedure.
    if fact.fact == "discount availability" and words(r"where|when|who|why|how|which|what|code\w*|apply|renew\w*", q):
        return None
    if fact.fact == "booking conditions" and words(WINDOW, q):
        return None
    if fact.fact == "booking window" and words(r"when|how late|deadline|cut[ -]?off", q) and not words(
            r"up to|before|prior to|by|until|same day|at least|ahead|advance", t):
        return None
    if restricted(q, t, fact) or not fares.fits(question, passage, fact) or not bound(question, passage, fact):
        return None
    return fact.fact


def review(question, lines, selected, scores):
    before = original.review(question, lines, selected, scores)
    source = before.scoped.original.selected
    cues = before.checks.missing + before.checks.outside
    # A missing rival, multiple selections or any independent challenge prevents retirement.
    if (not cues or not before.paired or len(source) != 1 or len(lines) < 2
            or before.compare is not None or before.scoped.prompts or before.scoped.preferred is not None):
        return before
    chosen, = source
    if not all(stronger(scores[k], scores[chosen]) for k in lines if k != chosen):
        return before
    fact = supported(question, lines[chosen], set(cues))
    if not fact:
        return before
    request = replace(before.request, kinds=(fact,), form=fact)
    return replace(before, request=request, matches={k: (fact,) if k == chosen else () for k in lines},
                   explained=before.explained + cues, paired=False,
                   checks=Check({k: v for k, v in before.checks.cues.items() if k not in cues}, (), ()))
