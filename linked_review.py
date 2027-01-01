"""Independent first readings for passenger questions. No citation or publication authority."""
from dataclasses import dataclass
import math
import re

from citation_watch import digest
from aligned_evidence import Alignment, WEIGHTS, features, linear
from context_guard import TIME, times, normal
from evidence_chain import separate
from passage_support import LEAD
from sentence_witness import anchors


# Conservative search variants, not assertions about the passenger or service.
ALIASES = (
    (r"how frequently", "how often"), (r"how much time", "how long"),
    (r"^is it possible to", "Can I"), (r"^am i able to", "Can I"),
    (r"^do i have to", "Must I"), (r"^do i need to", "Must I"),
    (r"^where can i find", "Where is"), (r"^is there a charge for", "Do I have to pay for"),
    (r"^how early should i", "How far in advance should I"), (r"prior notice", "advance notice"),
    (r"bring along", "bring"), (r"how far ahead", "how far in advance"),
    (r"modes of payment|payment options", "payment methods"),
    (r"^what happens if", "What if"), (r"^what is the cost of", "How much is"),
    (r"at what time", "when"), (r"^what time", "when"),
    (r"at no (?:extra )?(?:cost|charge)|free of charge|complimentary", "free"),
    (r"additional (?:fee|cost|charge)|extra (?:fee|charge)", "extra cost"),
    (r"reimbursement", "refund"), (r"money back", "a refund"),
    (r"on the web|over the internet", "online"),
    (r"make a reservation", "book"), (r"reserve a seat", "book a seat"),
    (r"prior to|ahead of", "before"), (r"subsequent to", "after"),
    (r"permitted", "allowed"), (r"prohibited", "not allowed"),
    (r"accessible to wheelchair users", "wheelchair accessible"),
    (r"baggage", "luggage"), (r"pushchair", "stroller"), (r"pushchairs", "strollers"),
    (r"bicycle", "bike"), (r"bicycles", "bikes"), (r"automobile", "car"), (r"automobiles", "cars"),
    (r"elevator", "lift"), (r"elevators", "lifts"), (r"pet dog", "dog"),
    (r"bathrooms?|restrooms?|lavatories", "toilets"),
    (r"round[- ]trip", "return trip"), (r"on[- ]board", "onboard"),
    (r"journey", "trip"), (r"pick[- ]up", "pickup"), (r"drop[- ]off", "dropoff"),
    (r"amend", "change"), (r"amendments?", "changes"), (r"(?<=to )purchase|(?<=i )purchase|(?<=we )purchase", "buy"),
    (r"depart", "leave"), (r"alight", "get off"),
)


def canonical(text):
    for pattern, word in ALIASES:
        text = re.sub(r"\b(?:"+pattern+r")\b", word, text, flags=re.I)
    return text


# Explicit passenger nouns only. Never copy a preceding reply or invent a missing subject.
SUBJECTS = {
    "ride": "bus|buses|coach|coaches|shuttle|shuttles",
    "rail": "train|trains|tram|trams",
    "water": "ferry|ferries|boat|boats|cruise|cruises|vessel|vessels",
    "transport": "tour|tours|trip|trips|transfer|transfers|route|routes|ride|rides",
    "fare": "ticket|tickets|voucher|vouchers|pass|passes|card|cards|coupon|coupons",
    "order": "reservation|reservations|booking|bookings|order|orders",
    "access": "lift|lifts|elevator|elevators|ramp|ramps|wheelchair|wheelchairs|plate|plates",
    "bag": "suitcase|suitcases|bag|bags|luggage|baggage",
    "cycle": "bike|bikes|bicycle|bicycles",
    "child": "child|children|kid|kids|baby|babies|infant|infants",
    "animal": "dog|dogs|pet|pets|animal|animals",
    "place": "station|terminal|stop|platform|gate|entrance|facility|desk|office|counter|pier|airport",
    "seat": "seat|seats|carriage|carriages|cabin|cabins",
}
GROUP = {n: family for family, words in SUBJECTS.items() for n in words.split("|")}
NOUN = re.compile(r"\b(?:"+"|".join(GROUP)+r")\b", re.I)
REFERENCE = re.compile(r"\b(?:(?P<det>that|this|these|those|the same)\s+(?P<noun>"+ "|".join(GROUP)
                       + r")|(?P<pronoun>it|its|they|them|their|those|these|there))\b", re.I)
MODIFIER = re.compile(r"\b(?:airport|replacement|express|local|night|late|early|last|first|regular|direct|return|single|temporary|paper|electronic|"
                      r"mobile|day|weekly|monthly|season|child|adult|family|group|advance|reserved|boarding|"
                      r"manual|electric|folding|wheelchair|private|shared|service|checked|carry-on|"
                      r"accessible|front|rear|upper|lower|parking|ticket|bike|rail|train|bus|ferry|shuttle|"
                      r"student|senior|discounted|connecting|outbound|inbound|guided|walking|evening|morning|small|large|first-class|standard|checked|domestic|international|reduced)\s+$", re.I)


def antecedents(question):
    found = []
    for m in NOUN.finditer(question):
        start = m.start()
        for _ in range(3):
            prefix = MODIFIER.search(question[:start])
            if not prefix:
                break
            start = prefix.start()
        if found and found[-1][1] > start:
            found.pop()
        found.append((start, m.end(), GROUP[m[0].lower()], question[start:m.end()]))
    return found


@dataclass(frozen=True)
class Request:
    original: str
    variant: str
    subject: str = ""
    unresolved: bool = False


def expand(part, previous=""):
    if not isinstance(part, str) or not part.strip() or len(part) > 2048:
        raise ValueError("Check question")
    if not previous:
        return Request(part, canonical(part))
    references = [m for m in REFERENCE.finditer(part)
                  if not (m["pronoun"] and re.search(r"\b(?:is|are|was|were)\s*$", part[:m.start()], re.I)
                          and m[0].lower() == "there")]
    if not references:
        return Request(part, canonical(part))
    if len(references) != 1 or re.search(r"\bis it (?:possible|necessary|true|safe) to\b", part, re.I):
        return Request(part, part, unresolved=True)
    ref = references[0]
    # A conditional subordinate clause can contain a different, non-subject noun.
    focus = re.split(r"\s+(?:if|when|unless|provided that)\s+", previous, maxsplit=1, flags=re.I)[0]
    prior = antecedents(focus) or antecedents(previous)
    if ref["noun"]:
        candidates = [p for p in prior if p[2] == GROUP[ref["noun"].lower()]]
    elif ref[0].lower() == "there":
        candidates = [p for p in prior if p[2] == "place"]
    elif re.search(r"\b(?:valid|redeem|expire|refund|pay with|use .+ to pay|cover the fare)\b", part, re.I):
        candidates = [p for p in prior if p[2] in {"fare","order"}] or prior
    elif re.search(r"\b(?:weight limit|capacity|how many people)\b", part, re.I):
        candidates = [p for p in prior if p[2] in {"ride","water","rail","access","transport","bag"}] or prior
    else:
        candidates = prior
    if len(candidates) != 1 or re.search(r"\b(?:either|versus|or)\b", previous, re.I):
        return Request(part, part, unresolved=True)
    subject = candidates[0][3]
    if ref["noun"] and candidates[0][2] not in {"ride", "cycle"}:
        # A booking, a ticket and a voucher cannot stand for one another.
        if ref["noun"].lower().rstrip("s") != subject.lower().split()[-1].rstrip("s"):
            return Request(part, part, unresolved=True)
    if ref[0].lower() in {"its", "their"}:
        replacement = "the "+subject+"'s"
    elif ref[0].lower() == "there":
        replacement = "at the "+subject
    else:
        replacement = "the "+subject
    resolved = part[:ref.start()]+replacement+part[ref.end():]
    if len(resolved) > 2048:
        return Request(part, part, unresolved=True)
    return Request(part, canonical(resolved), subject)


def requests(question):
    pieces = separate(question)
    if not pieces.parts:
        return (Request(question, question, unresolved=True),) if pieces.linked else (expand(question),)
    result = []
    for i, part in enumerate(pieces.parts):
        prior = pieces.parts[i-1] if i else ""
        result.append(expand(part, prior))
    return tuple(result)


def boundary(question, text):
    """Only mark clear, dated-within-a-day clock conflicts. Do not infer accessibility from hours."""
    point = times(question)
    if len(point) != 1:
        return ""
    t = normal(text)
    marks = list(TIME.finditer(t))
    stamp = times(text)
    if len(marks) != len(stamp) or not marks:
        return ""
    at = point[0]
    if len(stamp) == 1 and stamp[0] and at > stamp[0] and re.search(
            r"\b(?:until|till|ends at)\s*$", t[:marks[0].start()]):
        return "past_cutoff"
    if len(stamp) == 2 and re.search(r"\b(?:until|till|to|through)\b", t[marks[0].end():marks[1].start()]):
        a, b = stamp
        if (a < b and not a <= at <= b) or (a > b and b < at < a):
            return "outside_interval"
    return ""


def conflict(request, text):
    q, t = normal(request.variant), normal(text)
    if re.search(r"\b(?:how often|frequency|how frequently)\b", q):
        clock = boundary(q, t)
        if clock:
            return clock
    if re.search(r"\b(?:how far(?! (?:ahead|in advance|before))|distance|how many (?:miles|kilomet\w*))\b", q):
        if re.search(r"\b(?:minutes?|hours?|mins?)\b", t) and not re.search(
                r"\b(?:miles?|kilomet\w*|km|feet|yards?|met(?:er|re)s?|mi)\b", t):
            return "duration_only"
    if re.search(r"\bhow long\b", q) and re.search(r"\b(?:miles?|kilomet\w*|km)\b", t):
        if not re.search(r"\b(?:minutes?|hours?|mins?|days?|weeks?|months?|time|depends)\b", t):
            return "distance_only"
    return ""


TERMS = {
    "frequency": (r"how often|how frequently|frequency",
                  r"every (?:\w+ ){0,2}(?:minutes?|hours?|days?|weeks?)|(?:once|twice|\d+ times?) (?:a|an|per) (?:day|hour|week)|hourly|daily|weekly"),
    "duration": (r"how long|how much time|duration", r"\d+ (?:minutes?|hours?|days?|weeks?|months?|mins?|hrs?)"),
    "weight": (r"weight limit|how heavy|weigh|maximum weight", r"\d+ ?(?:kg|kilograms?|lb|lbs|pounds?)"),
    "price": (r"how much|cost|price|charge|fee|fare", r"free|no charge|complimentary|included|(?:usd|eur|gbp) \d+|\d+ (?:dollars?|pounds?|euros?)"),
    "payment": (r"cover|pay|usable|valid|accepted|accept|use", r"(?:separate|additional|another|new) (?:ticket|fare|payment)|(?:not |also )?accepted|valid (?:on|for)|can (?:use|pay)|includes? (?:the )?fare"),
    "location": (r"where|which (?:stop|gate|bay|platform)|location",
                 r"opposite|near|beside|outside|inside|across from|next to|in front of|behind|(?:bay|stop|gate|platform|stand) \w+"),
    "notice": (r"how far in advance|how early|how much notice",
               r"\d+ (?:minutes?|hours?|days?|weeks?) (?:in advance|before|prior)|at least \d+ (?:minutes?|hours?|days?|weeks?)"),
}
BROAD = set("train travel transfer bus rail station stop tour boat vehicle ticket trip group passenger"
            " journey place company departure arrival route ride operator area board way people"
            " fee fare cost hour minute time price charge much many day often frequently long old"
            " location advance notice far about pm am show up before after year week month much extra adult".split())


def supported_form(request, text):
    """Recognize a narrow, named answer type and independent subject anchors in the same sentence."""
    q = normal(request.variant)
    jobs = [k for k, (prompt, _) in TERMS.items() if re.search(r"\b(?:"+prompt+r")\b", q)]
    if not jobs or conflict(request, text) or len(jobs) > 1:
        return ""
    job, = jobs
    if job in {"payment", "location"} and not request.subject:
        return ""
    terms = {term for term in anchors(request.variant) - BROAD if not term.isdigit()}
    subject = anchors(request.subject) if request.subject else set()
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", text):
        t = normal(sentence)
        if not re.search(r"\b(?:"+TERMS[job][1]+r")\b", t):
            continue
        overlap = anchors(sentence) & terms
        if not overlap or (subject and not subject & anchors(sentence)):
            continue
        if job == "frequency":
            if times(q) and (len(times(t)) != 2 or not re.search(r"\b(?:until|to|through)\b", t)):
                continue
        elif job == "payment":
            # A pass restriction must name both the instrument and a distinct service.
            if not (overlap - subject):
                continue
        elif job == "location":
            if not (overlap & subject and overlap - subject):
                continue
        elif len(overlap) < 2:
            continue
        return job
    return ""

def score_one(question, texts, raw):
    return [linear(features(question, text, raw["scores"][j], raw["margins"][j],
                            raw["checks"][j], raw["alignment"][j]), WEIGHTS)
            for j, text in enumerate(texts)]


@dataclass(frozen=True)
class Result:
    earlier: object
    proposed: object
    reason: str


def compare(request, lines, base, extra):
    """Keep the original score threshold and one-line budget. No promotion from a sibling answer."""
    if not lines or not lines.keys() == base.keys() == extra.keys():
        raise ValueError("Check candidate IDs")
    if not all(math.isfinite(z) for group in (base, extra) for z in group.values()):
        raise ValueError("Non-finite score")

    def top(scores):
        return min(lines, key=lambda k: (-scores[k], digest(lines[k]), str(k)))
    first = top(base)
    old = first if base[first] >= LEAD else None
    if old is not None and not conflict(request, lines[old]):
        return Result(old, old, "check_reference" if request.unresolved else "preserved")
    if request.unresolved:
        return Result(old, None, "clarify_reference")
    grounded = {k: supported_form(request, t) for k, t in lines.items()}
    active = [k for k, reason in grounded.items() if reason]
    if len(active) == 1 and (active[0] == top(extra) or conflict(request, lines[top(extra)])):
        return Result(old, active[0], "explicit_"+grounded[active[0]])
    if request.original == request.variant and old is None:
        return Result(old, None, "insufficient")
    k = top(extra)
    if extra[k] < LEAD or conflict(request, lines[k]):
        return Result(old, None, "check_scope" if old is not None else "insufficient")
    if request.subject and not (anchors(request.subject) & anchors(lines[k])):
        return Result(old, None, "check_subject")
    return Result(old, k, "resolved_reference" if request.subject else "equivalent_wording")


class LocalScores:
    def __init__(self, models):
        from answerability import Reader
        from passage_judge import Judge
        from semantic_review import Verifier
        self.verifier, self.reader, self.judge = Verifier.open(models), Reader(models), Judge(models)
        self.encoder = Alignment(models)

    def __call__(self, q, texts):
        scores = self.verifier.scores(q, dict(enumerate(texts)))
        return dict(scores=[list(scores[i]) for i in range(len(texts))],
                    margins=[self.reader(q, t) for t in texts], checks=[self.judge(q, t) for t in texts],
                    alignment=self.encoder.read(q, texts))
