"""Link the audience to a nearby action. Only add evidence for editorial review."""
import re
from dataclasses import dataclass

import clause_reader as cr
from access_evidence import guard
from multilingual_review import STOP


def words(pattern):
    return re.compile(r"\b(?:" + pattern + r")\b", re.I)


# Keep the original text. Each span remains a pair of Python code-point offsets.
AUDIENCE = words(
    r"wheel[ -]?chairs?|mobility (?:aids?|scooters?|devices?|requirements|difficulties)|"
    r"reduced mobility|(?:disabled|blind|visually impaired) (?:passengers?|travell?ers?|customers?)|"
    r"(?:people|passengers?|customers?) with (?:a disability|disabilities)|"
    r"(?:special|passenger|boarding|travel|mobility|accessible|additional) assistance|"
    r"(?:need|require|request|book|arrange|provide|want|like)\w* (?:\w+ ){0,2}assistance|"
    r"fauteuils? roulants?|mobilité réduite|personnes? handicap[ée]es?|pmr|"
    r"mobilità ridotta|disabilità|assistenza|sedi[ae] a rotelle|sillas? de ruedas|movilidad reducida|"
    r"discapacidad|cadeiras? de rodas|mobilidade reduzida|deficiência|rollstuhl\w*|"
    r"mobilitätseingeschränkt\w*|eingeschränkter mobilität|rolstoel\w*|reisassistentie")
ASSIST = words(
    r"assistance|support|wheel[ -]?chairs?|mobility|accessible|boarding|ramp|"
    r"besoins|handicap|fauteuil|assistenza|necessità|asistencia|ayuda|assistência|auxílio|"
    r"mobilität|hilfe|rollstuhl\w*|unterstützung|assistentie")
# A request with timing, an obligation to have a travel companion or a
# passenger-directed action has stronger evidence than an amenity mention.
REQUEST = words(
    r"(?:let|make) us know|ask|contact|notify|tell|arrange|inform|advise|request|"
    r"pre[- ]?book\w*|booking|book|reserv\w*|call|provide|order|give us|"
    r"préven\w*|inform\w*|réserv\w*|contact\w*|demand\w*|communiqu\w*|"
    r"comun[ií]\w*|prenot\w*|richied\w*|avvis\w*|solicit\w*|avis\w*|"
    r"(?:vor)?anmeld\w*|mitteil\w*|buchen|bucht|aanmeld\w*|aanvrag\w*|doorgeven")
LIMIT = words(
    r"in advance|advance (?:notice|reservation|booking)|at least|ahead of|prior to|"
    r"before (?:you |the |your )?(?:travel|sail|depart|arriv|journey|trip|board|booking|flight)\w*|"
    r"(?:when|while|at (?:the )?time of) (?:you |making (?:your |a )?)?book\w*|"
    r"no later than|mandatory|required|compulsory|essential|necessary|must|"
    r"(?:\d+|one|two|three|four|six|eight|twelve|twenty[- ]four|forty[- ]eight)\s*[- ]?"
    r"(?:hours?|hrs?|minutes?|days?|heures?|jours?|ore|giorni|horas?|d[ií]as?|stunden|tage|uur)|"
    r"[àa] l['’]avance|avant (?:le|votre)|au (?:plus tard|moins)|obligatoire|indispensable|"
    r"n[ée]cessaire|imp[ée]rati\w*|almeno|anticip\w*|prima della|obbligatori\w*|"
    r"antelaci[óo]n|antecedência|antes (?:de|da|del)|al menos|obligatori\w*|necesari\w*|"
    r"vorab|im voraus|vor (?:der |dem )?(?:abfahrt|fahrtantritt|reiseantritt)|"
    r"spätestens|mindestens|erforderlich|notwendig|verplicht|vooraf|van tevoren")
PERSONAL = words(
    r"(?:must|should|need to|are required to|can only|have to|unable to|cannot|can't|will need to)"
    r".{0,55}?(?:accompanied|companion|independently|unassisted|without assistance|transfer from|board)|"
    r"(?:doivent|doit|debe\w*|devono|müssen|obligatori\w*).{0,50}?(?:accompagn\w*|acompañ\w*|begleit\w*)")
ADDRESS = words(
    r"you|your|please|us|our|call|tell|inform|notify|need to|make sure|kindly|"
    r"vous|votre|veuillez|auprès|devez|doivent|dovr\w*|tue|sue|viaje|contacte|"
    r"deber\w*|sua|por favor|bitte|sie|ihre\w*|jouw|uw")
RECOMMEND = words(
    r"(?:recommend|advise|encourage|ask) (?:that )?(?:all )?(?:passengers|customers|travell?ers|people)|"
    r"recommandons|recomendamos|raccomandiamo|empfehlen")
ROUTE = words(r"travel|board|book|use|take|via|utilis\w*|utili[cz]\w*|emprunt\w*|benutzen|nehmen")
DISTRACTOR = words(
    r"restaurants?|menus?|meals?|dinner|lunch|dining|bikes?|bicycles?|parking|pets?|newsletter|"
    r"refunds?|lost property|marketing|hotel|merchandise|complaints?|feedback|luggage storage|"
    r"about (?:the )?(?:tickets?|fares?|timetable|prices?)|car rental|taxi fare|gift shop|"
    r"vélos?|repas|mascotas|bicicletas|fahrrad\w*|haustiere|fiets\w*")
UNREQUIRED = words(
    r"not (?:necessary|required|mandatory|needed)|no (?:need|advance|reservation|booking)|"
    r"do not|don't|never|sans réservation|pas nécessaire|sin reserva|senza prenotazione|"
    r"nicht (?:notwendig|erforderlich)|keine (?:vor)?anmeldung|niet nodig")
REFERENCE = words(
    r"this|that|these|such|your needs|your requirements|us know|you need|for you|"
    r"donc|ainsi|pourquoi|celle-ci|ce service|vos besoins|questo|tale|este servicio|"
    r"para ello|neste caso|hierfür|dafür|diese\w*|hierover")
BREAK = re.compile(r"\n[ \t]*\r?\n|^[ \t]*(?:[-*•▪]|\d+[.)]\s)", re.M)


@dataclass(frozen=True)
class Clause:
    text: str
    left: int
    right: int

    def span(self, match):
        return [self.left + match.start(), self.left + match.end()]


def passages(value):
    """Emit either one sentence or an immediate pair, never an expanding context."""
    prev = None
    start = 0
    for end in [p.end() for p in STOP.finditer(value)] + [len(value)]:
        raw = value[start:end]
        left, start = start + len(raw) - len(raw.lstrip()), end
        body = raw.strip()
        if not body:
            continue
        if (len(body) > 500 or any(x in body for x in "?？|;") or
                DISTRACTOR.search(body) or UNREQUIRED.search(body)):
            prev = None
            continue
        current = Clause(body, left, left + len(body))
        if prev and (left-prev.right > 6 or BREAK.search(value[prev.right:current.right])):
            prev = None
        yield current, prev
        heading = (len(body.split()) <= 7 and len(body) < 70 and AUDIENCE.search(body)
                   and not re.search(r"[;!?|]", body))
        prev = current if body.endswith((".", "!", "。")) or heading else None


def link(current, previous):
    body = current.text
    audience = AUDIENCE.search(body)
    if audience:
        companion = PERSONAL.search(body)
        if companion:
            return current, audience, companion, "boarding"
        route = RECOMMEND.search(body)
        if route and ROUTE.search(body, route.end()):
            return current, audience, route, "route"
    elif previous and (companion := PERSONAL.search(body)) and (
            re.match(r"(?:you|they|these (?:passengers|customers)|vous|sie)\b", body, re.I)):
        if earlier := AUDIENCE.search(previous.text):
            return previous, earlier, companion, "boarding"
    request = REQUEST.search(body)
    if not request or not LIMIT.search(body):
        return None
    if audience:
        return current, audience, request, "booking"
    if not previous or not (audience := AUDIENCE.search(previous.text)):
        return None
    # A standalone booking deadline cannot be attributed to an earlier
    # wheelchair mention without a link back to the same need or reader.
    if not (REFERENCE.search(body) or ASSIST.search(body) or
            ADDRESS.search(body) and ASSIST.search(previous.text) and
            re.search(r"\b(?:notify|contact|inform|advise|call|prévenez|contactez|anmelden)\b", body, re.I)):
        return None
    return previous, audience, request, "booking"


def passenger_cue(text, row):
    """Offer one place to start a manual check, without changing the decision."""
    if not row["condition_spans"] and (match := AUDIENCE.search(text)):
        return list(match.span())
    return None


def apply(text, row):
    body = text.translate(cr.WIDE).replace("\u00a0", " ")
    for current, previous in passages(body):
        result = link(current, previous)
        if not result:
            continue
        source, need, action, reason = result
        left, right = source.left, current.right
        if any(a <= current.left and b >= right-1 for a, b in row["condition_spans"]):
            continue
        span = [left, right]
        ids = sorted(code for code in row["model"] if left <= row["evidence"][code][0] < right)
        guard(row, span, ids)
        row.setdefault("advice", []).append(dict(span=span, reason=reason,
            audience=source.span(need), action=current.span(action), adjacent=source != current))
    row["condition_spans"].sort()
    return row
