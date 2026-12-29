"""Route explicit assistance and conflicting lift roles to the human editor."""
import re

import clause_reader as cr
from access_evidence import guard
from linked_access import NEGATIVE
from multilingual_review import STOP

# Look for a request or a limitation, not just a mention of an amenity.
NEED = re.compile(
    r"\b(?:wheel[ -]?chairs?|mobility (?:aids?|scooters?|devices?)|disab(?:led|ilit(?:y|ies))|"
    r"reduced mobility|(?:require|need|request|want|like|requiring|needing)\w* "
    r"(?:\w+ ){0,2}(?:assistance|help|support)|(?:unable|cannot|can't) (?:to )?"
    r"(?:use|climb|access|reach|board)|(?:assist|help) (?:you|passengers|customers) "
    r"(?:with |to )?(?:board|travel)\w*|barrierefrei\w*|rollstuhl\w*|mobilitätseinschränk\w*|"
    r"mobilitätseingeschränkt\w*|behindertenausweis|handicap\w*|mobilité réduite|fauteuil roulant|"
    r"mobilidade reduzida|silla de ruedas|movilidad reducida|mobilità ridotta|"
    r"assist(?:ance|enza|ência) (?:service|spéciale|speciale|especial)|pmr)\b", re.I)
TASK = re.compile(
    r"\b(?:ask|advise|tell|notify|contact|speak to|inform|alert|approach|see|call|email|telephone|"
    r"request|reserve|arrange|book|pre-book|give|organise|organize|send|complete|fill in)\b"
    r"[^.!?;\n]{0,80}\b(?:crew|staff|attendant|driver|conductor|agent|team|operator|helpline|desk|"
    r"us|our|in advance|before|prior to|ahead|hours?|days?|notice|form|details|"
    r"alternative (?:travel|transport\w*)|taxi|shuttle|assistance|help|support|boarding)\b|"
    r"\b(?:call|phone|dial|contact|telephone)\s*[:+]?\s*\(?\d{2,}|"
    r"\b(?:will|can|must|should|please|need to|have to|are required to)\s+(?:be\s+)?"
    r"(?:contact|tell|notify|ask|advise|book|request|reserve|call|inform|parked|arrange|register)\w*\b|"
    r"\b(?:anmeld\w*|voranmeld\w*|angegeben|kontaktieren|benachrichtigen|mitteilen|"
    r"réserv\w*|demandez|appeler|prévenir|contacter|contactez|solicite\w*|"
    r"reservar|comun[ií]quese|contactar|contattare|richiedere|prenotare)\b", re.I)
# Descriptions of assistance provided, and lists of facilities, need a
# passenger-directed step, a deadline or an actual boarding restriction.
MOBILITY = re.compile(r"\b(?:boarding|board|wheel[ -]?chairs?|mobility|accessible|access|stairs?|"
                      r"platforms?|lifts?|elevators?|travel|ride|disab\w+|on board)\b", re.I)
GENERAL_HELP = re.compile(r"\b(?:need|request|want|like|require)\w* (?:extra |some |any )?(?:help|support)\b", re.I)
DIRECTION = re.compile(
    r"\b(?:if|when|who|where|before|prior|at least|must|need to|can|unable|will|would|"
    r"should|require\w*|to book|please|ask|inform|call|advise|notify|tell|contact|request|"
    r"mindestens|bitte|muss|bitten|erforderlich|notwendig|si|debe\w*|veuillez|il faut|"
    r"vous|se|puede\w*|para|per|è necessario)\b", re.I)
SUBSTITUTE = re.compile(r"대체|대신|代替|迂回|替代|改用|"
                        r"\b(?:alternative|substitute|replacement|backup|instead|ersatz\w*|"
                        r"remplacement|alternativ[oa])\b", re.I)


def apply(text, row):
    body = text.translate(cr.WIDE).replace("\u00a0", " ")
    prior = 0
    for end in [m.end() for m in STOP.finditer(body)] + [len(body)]:
        part = body[prior:end]
        left, prior = prior + len(part) - len(part.lstrip()), end
        if not part.strip() or len(part) > 400 or any(p in part for p in "?？|"):
            continue
        conflicting = []
        if SUBSTITUTE.search(part):
            for role in ("goods", "staff"):
                for item in row.get(role, []):
                    if left <= item["span"][0] < end:
                        conflicting.append(item["id"])
        span = [left, end]
        if conflicting:
            row.setdefault("substitute_check", []).append(dict(span=span, ids=sorted(set(conflicting))))
        elif (NEGATIVE.search(part) or GENERAL_HELP.search(part) and not MOBILITY.search(part)
              or not NEED.search(part) or not DIRECTION.search(part)
              or not TASK.search(part)):
            continue
        if not any(a < end and b > left for a, b in row["condition_spans"]):
            ids = sorted(code for code in row["model"] if left <= row["evidence"][code][0] < end)
            guard(row, span, ids)
    row["condition_spans"].sort()
    return row
