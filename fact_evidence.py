"""Trace a candidate to a local passage and check the requested subject and fact separately."""
from dataclasses import dataclass
import re

from answer_form import evaluate as previous, concepts, words
from evidence_scope import normal
from passage_support import Decision
from subject_review import topics
from single_passage import POLAR, ANSWER

# Passenger and facility constraints. Omit general transport vocabulary like routes and vehicles.
SPECIFIC = frozenset({
    "children", "students", "senior passengers", "group travel", "accessibility", "companions",
    "animals", "cycles", "baggage", "parking", "seating", "meals", "identification",
    "stroller", "internet", "toilet", "weather", "smoking", "cash", "card", "receipts",
    "account access", "lost property", "power supply", "ticket delivery", "refund"
})
EXPAND = {
    "accessibility": r"reduced mobility|adapted|stair[- ]?free|steps?|stairs?|hydraulic|walkers?|ada|scooters?",
    "cycles": r"bicycling|cycle|cycling|biking",
    "children": r"famil(?:y|ies)|parent\w*|toddlers?|years? old|age[ds]?|accompanied|youngsters?",
    "group travel": r"private|exclusive|entire|large parties|number of passengers|capacity|\d+ (?:people|passengers)",
    "meals": r"drinks?|beverages?|refreshments?|snacks?|cafe|restaurant|lunch|dinner|eat|buffet|bar",
    "parking": r"park\w*|lots?|garage|leave (?:your|a) (?:vehicle|car)",
    "weather": r"storms?|sunny|cold|hot|heat|wet|rain\w*|fog\w*|snow\w*|temperature\w*|winds?",
    "ticket delivery": r"mail\w*|pick[- ]?up|will call|ticket collection|download\w*|show your|confirmation",
    "refund": r"refundable|reimburse\w*|no returns?|money back|credit|final sale|sales are final",
    "cash": r"banknotes?|coins?|exact change|cards? only|cashless",
    "card": r"visa|mastercard|credit|debit|contactless|cash only",
    "identification": r"documents?|proof|recognised id|photo|credential\w*|licen[cs]e",
    "seating": r"benches?|stand|standing|assigned|unassigned|first come|tables?",
    "baggage": r"suitcases?|personal effects|compartments?|overhead",
    "internet": r"wireless|connectivity|network|hotspot",
}
EXPANSIONS = {k: words(v) for k, v in EXPAND.items()}
POLICY = words(r"allow\w*|permit\w*|prohibit\w*|welcome|must|need to|only|available|included|"
               r"offer\w*|may|can|cannot|can't|will|require\w*|able to|are not|do not|don't|we have|no|yes")
LINK = words(r"please (?:see|check|visit|contact)|find (?:out|more)|click|refer to|visit|website|contact us|"
             r"for (?:more|further|additional) (?:details|information)|follow (?:the|this) link")
NUMBER = r"\d|one|two|three|four|five|six|seven|eight|nine|ten|half|an?"
MONEY = re.compile(r"[$£€¥₹]\s*\d|\d\s*(?:[.,]\d+)?\s*(?:dollars?|pounds?|euros?|USD|CAD|GBP|EUR|%)\b|"
                   r"\b(?:free|complimentary|included|no (?:extra |additional )?(?:cost|charge|fee)|"
                   r"varies|depend\w*|vary|starting at|per person|half price|full fare|surcharge)\b", re.I)
DURATION = re.compile(r"\b(?:"+NUMBER+r"|\d+)[ -]*(?:(?:business|calendar|working|consecutive|full|complete) )?(?:mins?|minutes?|hours?|days?|weeks?|months?|years?)\b")
SCHEDULE = re.compile(r"\d{1,2}(?::\d\d|\s*[ap]\.?m)|\b(?:noon|midnight|daily|weekdays?|weekends?|"
                      r"sundays?|mondays?|tuesdays?|wednesdays?|thursdays?|fridays?|saturdays?|"
                      r"morning|evening|afternoon|sunset|earl\w*|prior|before|after|advance|always|never|"
                      r"immediately|upon|once|until|season\w*|year[- ]round|varies|depend\w*|regularly)\b")
STORAGE = words(r"stored|storing|stow\w*|hold|lockers?|overhead|under\w*|beneath|compartments?|"
                r"racks?|trunk|boot|storage|luggage areas?|bays?|next to|at your feet|on your lap|kept")
PLACE = words(r"at|in|by|on|beside|near|along|behind|between|next to|opposite|outside|inside|"
              r"from|under|below|terminal|station|pier|depot|counter|platform|gate|road|street|address|online")
CONTACT = re.compile(r"@|https?://|\d[\d ()+.-]{5,}\d|\b(?:call|email|telephone|write to|contact|"
                     r"talk to|ask|visit|via|submit|reach out|form|customer service|phone)\b")


def subjects(text):
    # Ordinary help with a transaction does not imply a physical access condition.
    basic = re.sub(r"\bassistance (?:with |in )?(?:buying|purchasing|booking|paying|ordering|changing)\b", "", text)
    return (topics(basic) | concepts(basic)) & SPECIFIC


def mentioned(text):
    return subjects(text) | {k for k, p in EXPANSIONS.items() if p.search(text)}


def request(q):
    if words(r"where|location").search(q) and (words(r"store\w*|stow\w*").search(q)
            or (words(r"keep|put|leave").search(q) and subjects(q) & {"baggage", "cycles", "stroller"})):
        return "storage"
    if words(r"what (?:is|are) .{0,30}(?:cost|price|fare|fee)s?|how much (?:is|are|does|will|do)|"
             r"what (?:does|will) .{0,32}cost").search(q):
        return "amount"
    if words(r"how long|how often|how far in advance|how early|how late|how many (?:minutes|hours|days)").search(q):
        return "interval"
    if words(r"what time|when (?:is|are|will|does|do|should|can)|opening hours|operating hours").search(q):
        return "timing"
    if words(r"how (?:can|do|should|may) .{0,14}(?:contact|reach|ask|report|complain|notify)").search(q):
        return "contact"
    if words(r"where|location|address").search(q):
        return "place"
    if words(r"how many|how much (?:luggage|baggage)|weight limit|size limit").search(q):
        return "quantity"
    if words(r"fees?|surcharge[s]?|extra (?:cost|charge)|additional (?:cost|charge)").search(q) and POLAR.match(q):
        return "charge"
    if POLAR.match(q):
        return "policy"
    return "unspecified"


def matches(kind, t):
    if kind == "quantity":
        return bool(re.search(r"\d|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|half|"
                              r"single|none|no|unlimited|any|depends|varies)\b", t))
    if kind == "storage":
        return bool(STORAGE.search(t))
    if kind == "amount":
        return bool(MONEY.search(t))
    if kind in ("interval", "timing"):
        return bool(SCHEDULE.search(t) or DURATION.search(t))
    if kind == "contact":
        return bool(CONTACT.search(t))
    if kind == "place":
        return bool(PLACE.search(t))
    if kind == "charge":
        return bool(MONEY.search(t) or ANSWER.search(t) or words(
            r"pay|applies|apply|incur|charged|waived|without charge").search(t))
    return kind == "policy" and bool(POLICY.search(t))


def fragments(text):
    start = 0
    for m in re.finditer(r"(?<=[.!?;])\s+|\n+|\s+(?=(?:but|whereas|while)\s)", text):
        if text[start:m.start()].strip():
            yield start, m.start()
        start = m.end()
    if text[start:].strip():
        yield start, len(text)


@dataclass(frozen=True)
class Evidence:
    kind: str
    subjects: tuple
    state: str
    span: tuple = ()


def examine(question, passage):
    q, t = normal(question), normal(passage)
    kind = request(q)
    need = subjects(q)
    names = tuple(sorted(need))
    missing = bool(need and not need & mentioned(t))
    # A specific question that only shares generic context is a misleading match.
    if missing and (len(t.split()) > 4 or (mentioned(t) and not ANSWER.match(t))):
        return Evidence(kind, names, "subject_missing")
    if (kind in ("charge", "place", "storage", "timing", "interval", "quantity") and LINK.search(t)
            and not ANSWER.match(t) and len(t.split()) <= 24 and not re.search(r"\d|[$£€¥]", t)
            and not words(r"on board|counter|online|tickets? office|free|complimentary|only|included").search(t)
            and not words(r"contact|where can i find|more information|find out").search(q)):
        return Evidence(kind, names, "referral_only")
    if kind not in ("policy", "unspecified") and not matches(kind, t):
        return Evidence(kind, names, "fact_missing")
    if ("accessibility" in need and len(need) > 1 and "accessibility" not in mentioned(t)
            and not ANSWER.match(t) and not words(r"wide|level|handrail\w*|access\w*").search(t)):
        return Evidence(kind, names, "access_unverified")
    conflict = ambiguous = False
    for start, end in fragments(passage):
        unit = normal(passage[start:end])
        if not matches(kind, unit):
            continue
        expressed = mentioned(unit)
        conflict |= bool(need and expressed and need.isdisjoint(expressed))
        ambiguous |= not expressed or bool(need & expressed)
        if ((need and need <= expressed) or
                (not need and kind not in ("policy", "unspecified", "place"))):
            return Evidence(kind, names, "candidate_sentence", (start, end))
    # Another subject elsewhere in the paragraph cannot supply the requested value.
    if conflict and not ambiguous and kind in ("storage", "amount", "interval", "quantity"):
        return Evidence(kind, names, "different_fact_subject")
    return Evidence(kind, names, "review_context")


def decide(q, lines, signals):
    d = previous(q, lines, *signals)
    if d.line is None:
        return d, None
    finding = examine(q, lines[d.line])
    if finding.state not in ("candidate_sentence", "review_context"):
        return Decision("abstain", basis=finding.state), finding
    return d, finding
