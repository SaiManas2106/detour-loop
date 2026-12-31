"""Classify the requested fact separately from background nouns in English rider questions."""
from dataclasses import dataclass
import re

import condition_review
from evidence_check import Check, assess
from evidence_scope import Scoped, applicability, days, normal, target_present
from semantic_review import MARGIN, evaluate, preference

REASON = "reason"
REQUIRE = "requirements"
COST = "cost"
PRICE = "price or fee"

WHY = re.compile(r"\b(?:why|how come|what (?:is|are|causes?) (?:the )?(?:reasons?|purpose|rationale)|"
                 r"what (?:causes?|explains?)|reason for|purpose of|what makes .{0,55} (?:expensive|necessary))\b")
MONEY = r"(?:fees?|fares?|prices?|costs?|charges?|surcharge|rates?|pricing|amount (?:due|payable))"
PAY = re.compile(r"\b(?:how much(?: (?:more|extra))?(?! (?:more |extra )?(?:time|room|space|weight|luggage|baggage|"
                 r"(?:advance )?notice|walking|earlier|further|longer|later|faster|slower|distance|water|fuel|cash (?:can|may)))"
                 r"|(?:what|which)(?:'s| is| are| will be)? (?:the |a |my |an? |your )?(?:\w+[ -]){0,3}"+MONEY+
                 r"|what (?:do|will|would|must|should) .{1,40} (?:pay|be charged)|what .{0,25}costs?(?:\?|$)|"
                 r"what (?:does|will|would) .{0,48} (?:cost|pay)|what amount .{0,18}pay)\b")
CHARGE = re.compile(r"\b(?:(?:is|are|will|do|does|can|must|would) .{0,55}(?:pay|charged|charge|cost (?:extra|more)|"
                    r"(?:extra |additional )?(?:fee|surcharge)|cost (?:anything|money)|ride free|free of charge|travel free|"
                    r"(?:ride|bus|train|pass|parking|travel|transport|service|ticket|ferry|trip|transfer) (?:for .{1,18} )?free)|"
                    r"do .{1,35} (?:need|have) to pay|(?:extra|additional) (?:fee|charge)|no (?:extra )?charge)\b")
ITEMS = re.compile(r"\b(?:documents?|paperwork|identification|id|ids|identit(?:y|ies)|proof|forms?|information|"
                   r"details?|data|credentials?|evidence|things|items?|materials?)\b")
NECESSARY = re.compile(r"\b(?:need(?:ed|s)?|require(?:d|s|ments?)?|mandatory|obligatory|compulsory|"
                       r"necessary|must|have to|prerequisites?|conditions? for|eligible|eligibility|qualify)\b")
BRING = re.compile(r"\b(?:show|present|bring|provide|supply|submit|take with|carry|produce|give|fill (?:in|out)|"
                   r"enter|upload|prepare|have (?:with|on) me)\b")
DEADLINE = re.compile(r"\b(?:when|how (?:many|long|early|late|far)|what time|which day|in advance|"
                      r"notice|ahead of|deadline|before (?:the )?(?:flight|journey|trip|departure))\b")
SPLIT = re.compile(r"[?;]+|\b(?:and|or|also|plus)\s+(?=(?:why|how|what|which|must|do|does|is|are|can|will|when|where)\b)")
NOT_FARE = re.compile(r"\b(?:charge (?:a |an |my |the )?(?:device|phone|battery|laptop|electric|car|tablet)|"
                      r"payment (?:methods?|options?)|how (?:do|can|should) .{0,25}(?:pay|buy)|"
                      r"where (?:do|can|should) .{0,30}(?:pay|buy)|(?:pay|purchase) (?:by|with|using|online)|"
                      r"(?:price|fare) (?:increases?|changes?|difference|adjustments?)|fee waivers?)\b")


@dataclass(frozen=True)
class Request:
    kinds: tuple
    form: str
    amount: bool
    multiple: bool


NON_MONEY = re.compile(r"\b(?:how much (?:more |extra |additional |advance |further )?(?:time|space|notice|"
                       r"room|weight|luggage|baggage|walking|later|earlier|faster|slower|longer|distance|liquid|"
                       r"food|water|fuel)|what (?:time|day|date)|how (?:many|early|late|often|long|far))\b")


def classify(question):
    text = normal(question)
    kinds, form, amount = [], "", False
    clauses = [p.strip(" ,.?!") for p in SPLIT.split(text) if p.strip(" ,.?!")]
    for part in clauses:
        # A statement of intent before a new question is context, not a second request.
        part = re.split(r"\.\s+(?=(?:why|who|do|is|how|what|which|must|can|when|where)\b)", part)[-1]
        if WHY.search(part):
            kinds.append(REASON)
            continue
        if NON_MONEY.search(part):
            continue
        if not NOT_FARE.search(part) and PAY.search(part):
            kinds.append(COST)
            amount = True
            continue
        if not NOT_FARE.search(part) and CHARGE.search(part):
            kinds.append(COST)
            continue
        if re.search(r"\b(?:which|what)\b", part) and (
                (ITEMS.search(part) and (BRING.search(part) or NECESSARY.search(part)))
                or re.search(r"\bwhat (?:do|will|would|must|should) .{1,26} (?:need|have to|bring|show|provide|present)\b", part)
                or re.search(r"\bwhat (?:is|are|will be|do .{0,20}) (?:the )?(?:required|needed|necessary|requirements|conditions)\b", part)):
            if not re.search(r"\bwhat (?:time|day|date|type of ticket|route|stop|platform)\b", part):
                kinds.append(REQUIRE)
                form = "items" if ITEMS.search(part) else "action"
                continue
        if NECESSARY.search(part) and re.search(
                r"\b(?:do|does|will|am|are|is|must|have|would|can|what|who|how)\b", part
        ) and not re.search(r"\b(?:when|how (?:early|long|late|many|far)|which (?:route|stop)|where)\b", part):
            kinds.append(REQUIRE)
            form = "policy"
    return Request(tuple(dict.fromkeys(kinds)), form, amount, len(clauses) > 1)


# A word shared with a question is not evidence by itself. Require the shape of the requested answer too.
STOP = set("""what which when where they their your would could please there that this have about fare much will
need must does price cost fees charge ticket travel from with booking make reservation required bring show
reason because take like want should some being same only information details provide after before
service without online passenger under require using during also document
other just going available""".split())


def terms(text):
    return {word.removesuffix("s") for word in re.findall(r"[^\W_]{4,}", text)
            if word.removesuffix("s") not in STOP}


CAUSE = re.compile(r"\b(?:because|due to|as a result|caused by|in order to|this (?:allows|means|helps|ensures|enables)|"
                   r"so (?:that|we can|you can|our)|(?:to|for) (?:help|ensure|enable|protect|avoid|prevent|cover|reduce|"
                   r"maintain|improve|comply|support|allow|meet|safety|security|operational reasons)|"
                   r"(?:required|mandated) by|(?:reason|purpose) (?:is|for)|reflects? (?:the |our )?(?:cost|time)|"
                   r"helps? (?:us |to )?(?:keep|cover|ensure|prevent|provide|reduce)|pays? for)\b")
COMPARE = re.compile(r"\b(?:same|equal|identical|equivalent|similar|both|difference|different|more than|less than)\b")
MEASURE = re.compile(r"\b(?:amount|space|size|weight|room|length|distance|time|area|capacity|work|resources?|"
                     r"equipment|category|class|risk|zone|costs|expenses|demand)\b")
CURRENCY = re.compile(r"(?:[$£€¥₹]\s*(?:\d|\.\d)|\b(?:usd|eur|gbp|cad|aud|nzd|sek|inr|chf|kr)\s*\d|"
                      r"\b(?:\d+(?:[.,]\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|half)\s*"
                      r"(?:¢|pence\b|p\b|dollars?\b|pounds?\b|cents?\b|euros?\b|usd\b|eur\b|gbp\b|kr\b|sek\b|€))")
ZERO = re.compile(r"\b(?:at no (?:extra |additional )?(?:charge|cost)|free of charge|no (?:additional |extra )?"
                  r"(?:charge|cost|fare|fee|surcharge)|(?:travel|ride|go|board|sail|carried|carriage|admission|"
                  r"parking|fare|ticket|entry|service|trips?|transfers?|children|kids|bikes?|pets?) (?:is |are )?"
                  r"(?:for )?free|free (?:of charge|rides?|travel|admission|parking|tickets?|fares?|transfers?)|"
                  r"(?:do not|don't|does not|doesn't) (?:have to |need to )?pay|"
                  r"(?:is|are) included in (?:the |your )?(?:price|fare|ticket))\b")
FEE_POLICY = re.compile(r"\b(?:yes|no)\b[,.!]|(?:\b(?:fee|surcharge|charge|fare) (?:will |may |does )?"
                        r"(?:apply|applies|is (?:required|payable))|must pay|pay (?:an? |the )?(?:additional|extra|full))\b")
PROOF = tuple(re.compile(r"\b(?:"+r+r")\b") for r in (
    r"(?:photo |valid |government[ -]issued )?(?:id|identification|identity card|identity document)|passport|licen[cs]e",
    r"address|postcode|zip code", r"date[s]? of birth|birth date|birth certificate|age",
    r"telephone|mobile|phone|contact number", r"e[ -]?mail", r"credit card|debit card|payment card",
    r"registration|licen[cs]e plate|vehicle number", r"name|surname", r"visa|permit|certificate|proof of \w+",
    r"boarding pass|ticket|confirmation|booking reference|receipt|reservation number|application form"))
RULE = re.compile(r"\b(?:you (?:must|should|need|will need|have to|are required)|must|shall|requires?|"
                  r"required|compulsory|mandatory|not necessary|need not|do not need|no .{1,25} (?:is )?needed|"
                  r"only if|only available to|qualify|eligible|have to|will need|not permitted|not allowed)\b")
INSTRUCTION = re.compile(r"(?:^|[.:!]\s+|\b(?:please|must|should|need to|have to|can|kindly)\s+)"
                         r"(?:bring|show|provide|enter|submit|present|fill in|complete|upload|carry|supply|"
                         r"produce|select|display|scan|attach|register|obtain|sign|apply|check in)\b")

# Avoid mistaking a price for one passenger, item or service for the cost of another.
SUBJECTS = [re.compile(r"\b(?:"+expr+r")\b") for expr in (
    r"dogs?|pets?|animals?|cats?", r"bicycles?|bikes?|cycles?", r"children|child|kids?|infants?|minors?",
    r"adults?", r"students?", r"seniors?|pensioners?", r"luggage|baggage|bags?", r"wheelchairs?|power chairs?",
    r"parking|park my car|car park", r"refund\w*|reimburs\w*", r"replac\w*|damaged|broken|exchange\w*",
    r"deposit\w*", r"cancell?\w*", r"reservation\w*|book\w*|prebook\w*", r"rent\w*|hire\w*",
)]


def price_match(q, t, request):
    needs = {i for i, marker in enumerate(SUBJECTS) if marker.search(q)}
    subjects = {i for i, marker in enumerate(SUBJECTS) if marker.search(t)}
    if not needs <= subjects:
        return False
    if not needs and subjects and not re.search(r"\b(?:regular|standard|general|base|full|one.way) fare\b", t):
        return False
    if not request.amount and FEE_POLICY.search(t) and (terms(q) & terms(t) or re.search(r"\b"+MONEY+r"\b", t)):
        return True
    if ZERO.search(t) and not re.search(r"\b(?:not|never|no longer) (?:free|included)\b", t):
        return True
    if not CURRENCY.search(t):
        return False
    if re.search(r"\b(?:charges?|costs?|fare[s]?|price[s]?|fee[s]?|tickets?|pay|rates?|per|each)\b", t):
        return True
    return bool(terms(q) & terms(t)) or len(t.split()) <= 5


def evidence(q, text, request):
    """Return kinds with positive cues. Unknowns stay unknown. Neither IDs nor scores enter this step."""
    t = normal(text)
    if not request.kinds or applicability(
            condition_review.condition_text(q), condition_review.condition_text(text)).conflicts:
        return ()
    q = normal(q)
    if days(q) and days(t) and days(q).isdisjoint(days(t)):
        return ()
    overlap = terms(q) & terms(t)
    cues = []
    if REASON in request.kinds:
        shared_detail = any(p.search(q) and p.search(t) for p in (re.compile(r"\b"+MONEY+r"\b"), *SUBJECTS))
        if (overlap or shared_detail) and (CAUSE.search(t) or (
                COMPARE.search(q) and COMPARE.search(t) and MEASURE.search(t))):
            cues.append(REASON)
    if REQUIRE in request.kinds:
        count = sum(bool(pattern.search(t)) for pattern in PROOF)
        list_request = request.form == "items"
        if list_request and count >= 2 and (RULE.search(t) or INSTRUCTION.search(t) or count >= 3):
            cues.append(REQUIRE)
        elif (overlap and (not list_request or count)
              and (INSTRUCTION.search(t) or RULE.search(t))):
            cues.append(REQUIRE)
    # Keep amounts tied to one statement. A price elsewhere in a paragraph may refer to a different rider.
    statements = re.split(r"(?<=[.!?;])\s+", t)
    if COST in request.kinds and any(price_match(q, statement, request) and (
            not days(q) or not days(statement) or days(q).intersection(days(statement))) for statement in statements):
        cues.append(COST)
    return tuple(cues)


def resolved(q, request, supported):
    # Only replace an incidental keyword check after finding evidence of the requested kind.
    # An explicit second question, time, access constraint or quantity keeps its original safeguard.
    if len(request.kinds) != 1 or request.multiple or not set(request.kinds) <= supported:
        return set()
    kind, = request.kinds
    satisfied = set()
    if kind == COST:
        satisfied.add(PRICE)
        # Background booking language must not turn a quoted fare into a mandatory booking check.
        if not NECESSARY.search(q) and not DEADLINE.search(q):
            satisfied.add("booking policy")
    if kind == REASON and not re.search(r"\bhow much\b", q):
        satisfied.update((PRICE, "booking policy", "rental availability", "payment by card"))
    if kind == REQUIRE and request.form in ("items", "action"):
        satisfied.add("booking policy")
        if not DEADLINE.search(q):
            satisfied.add("advance notice")
        if re.search(r"\b(?:hire|rental|rented) (?:vehicl\w*|car|bike|van|equipment)\b", q):
            satisfied.add("rental availability")
    return satisfied


@dataclass(frozen=True)
class Advice:
    request: Request
    checks: Check
    scoped: Scoped
    matches: dict
    explained: tuple
    compare: object
    visible: tuple
    paired: bool


def review(question, lines, selected, scores):
    """Combine the old checks, scope guard and answer type. Never remove an earlier visible line."""
    selected = tuple(selected)
    prior = evaluate(question, lines, selected, scores)
    scoped = condition_review.review(question, lines, prior)
    check = assess(question, lines, selected)
    q = normal(question)
    request = classify(q)
    matches = {k: evidence(question, t, request) for k, t in lines.items()} if request.kinds else {}
    support = set().union(*(matches.get(k, ()) for k in selected))
    resolved_here = resolved(q, request, support)
    explained = tuple(k for k in check.missing + check.outside if k in resolved_here)
    checks = Check({k: v for k, v in check.cues.items() if k not in explained},
                   tuple(k for k in check.missing if k not in explained),
                   tuple(k for k in check.outside if k not in explained))
    proposed = scoped.compare
    one = len(request.kinds) == 1 and not request.multiple

    # A passage that shares only the booking terms can stay in view as context.
    def weak_alternative(k):
        return (one and bool(support) and not matches.get(k)
                and bool(explained) and not scoped.prompts and not checks.missing)

    if proposed is not None and weak_alternative(proposed):
        proposed = None
    needs = set(request.kinds) - support
    # A currency the old check does not recognize can still merit a comparison.
    # If exactly one passage qualifies, keep the prompt and show where to look.
    price_only = one and request.amount and checks.missing == (PRICE,)
    if needs and proposed is None and (not checks.missing or price_only):
        # Reuse the passage margin even if both scores are positive.
        best_q = max(scores[k][0] for k in selected)
        best_r = max(scores[k][1] for k in selected)
        # A specific request for documents can be answered by an enumerated checklist.
        # Only raise this contrast when the proposal has no document cue of its own.
        checklist = (one and request.form == "items"
                     and not any(p.search(normal(lines[k])) for k in selected for p in PROOF))
        # A non-price use of "free" can satisfy a literal price check. Point to a unique
        # actual fare when the chosen passage has neither an amount nor a zero-fare cue.
        wrong_day = (one and request.amount and bool(days(q)) and all(
            days(normal(lines[k])) and days(q).isdisjoint(days(normal(lines[k]))) for k in selected))
        ambiguous_price = (one and request.amount and all(
            re.search(r"\b(?:free|complimentary)\b", normal(lines[k]))
            and not CURRENCY.search(normal(lines[k])) for k in selected))
        candidates = []
        for k, text in lines.items():
            if k in selected or not needs.intersection(matches[k]) or not target_present(q, text):
                continue
            t = normal(text)
            rank = (scores[k][0] > best_q and scores[k][1]-best_r >= MARGIN
                    and (scores[k][1] >= 0 or bool(terms(q) & terms(t))))
            if rank or price_only or ambiguous_price or wrong_day or (checklist and sum(bool(p.search(t)) for p in PROOF) >= 3):
                candidates.append(k)
        if len(candidates) == 1:
            proposed = candidates[0]
    if proposed is not None and price_only and COST in matches.get(proposed, ()):
        checks = Check({**checks.cues, PRICE: (proposed,)}, (), checks.outside + (PRICE,))
    visible = scoped.visible
    if proposed is not None and proposed not in visible:
        visible += (proposed,)
    # Repeat the frozen diagnostic with just the proposed line in the detail check.
    # Keep every independent reason for a challenge even when one lexical cue was incidental.
    paired = bool(checks.missing or checks.outside or scoped.prompts or proposed is not None)
    if len(lines) == 2 and len(selected) == 1:
        source, = selected
        other, = lines.keys() - {source}
        stronger = preference(scores[source], scores[other]) == "second"
        if (stronger and other not in scoped.differences and not weak_alternative(other)
                and target_present(question, lines[other])):
            paired = True
    return Advice(request, checks, scoped, matches, explained, proposed, visible, paired)


def challenge(question, proposed, alternate, first_score, other_score):
    old = condition_review.challenge(question, proposed, alternate, first_score, other_score)[1]
    result = review(question, {"x": proposed, "y": alternate}, ["x"], {"x": first_score, "y": other_score})
    return old, result.paired
