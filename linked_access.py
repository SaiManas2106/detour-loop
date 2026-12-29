"""Bind a rider restriction to its instruction without crossing intervening advice."""
import re

import clause_reader as cr
from access_evidence import guard
from access_instructions import NEED
from multilingual_review import AUDIENCE, KR_BLOCK, KR_UNIT, STOP, offer, printed

# Both word orders occur in Korean. Require an adjacent equipment noun,
# printed suffix and boarding action. A bare noun after an ID can be a landmark.
CABIN = r"(?:엘[리레]베이터|승강기)"
KR_USE = re.compile(r"\s*[를을에도]?\s*(?:타고|타세요|(?:이용|탑승|갈아타)(?=\s*(?:$|[.。,]|하|해|할|면|고|바)))")
OTHER_PURPOSE = re.compile(r"운송|이삿짐|운반|전용|피난|비상|사용\s*금지|[?？]|"
                           r"(?:이용|탑승|타)하지|타지|[～~–—-]\s*\d+\s*호기")

# A request for human help is different from the presence of a lift.
PEOPLE = re.compile(
    r"\b(?:(?:passengers?|riders?) (?:who )?(?:need|require) (?:help|support|assistance)|"
    r"disabled (?:people|passengers|customers|travel[l]?ers)|(?:mobility|visually|hearing)[ -]impaired|"
    r"mobilitätseinschränkung\w*|reisende mit (?:einer )?behinderung|handicap(?:ée?s?)?|"
    r"mobilità ridotta|mobility difficulties|silla de ruedas|mobilidade condicionada|"
    r"special assistance|boarding assistance|accessibility assistance|assistance (?:with|to) (?:board|travel)\w*|"
    r"unable to (?:access|reach|board)|(?:necesit\w*|precis\w*) (?:ayuda|asistencia|assistência))\b", re.I)
SERVICE = re.compile(
    r"\b(?:please (?:call|contact|ask|speak|notify|book|request|inform|report)|"
    r"(?:must|should|can|may|need to|have to) (?:contact|call|book|request|notify|ask|arrange|inform)|"
    r"(?:contact|call|ask|notify|book|request|reserve|arrange|advise|speak to|tell|inform) "
    r"(?:us|our|staff|your|the (?:driver|station|train|staff|team)|in advance|at least|before)|"
    r"(?:call|dial|phone) [+(]?\d+|(?:assist|help) you (?:to )?(?:board|access|reach)|"
    r"wenden|anmelden|melden|auszuweichen|ausweichen|buchen|informieren|"
    r"contacte[rz]?|appele[rz]|réserve[rz]|demande[rz]|(?:por favor )?(?:avise|llame|solicite|ligue)|"
    r"entre em contac?to|contattare|rivolgersi)\b", re.I)
REFER = re.compile(r"^(?:(?:these|those|affected|such) (?:passengers|customers|travel[l]?ers|riders)|"
                   r"(?:in (?:this|such) (?:cases?|circumstances)|for (?:assistance|help))\b|"
                   r"betroffene (?:fahrgäste|reisende)|in (?:diesem fall|diesen fällen)|"
                   r"dans ce cas|en este caso|nestes casos|please (?:call|contact|ask|notify|book) "
                   r"(?:[+(]?\d|(?:our |the )?(?:driver|crew|staff|station|assistance|mobility|help|team)\b))", re.I)
RESERVE = re.compile(
    r"\b(?:(?:eine |eine vorherige )?(?:voranmeldung|anmeldung|reservierung) (?:ist )?(?:erforderlich|notwendig)|"
    r"(?:advance (?:notice|booking|reservation)|pre[- ]booking) (?:is )?(?:required|essential)|"
    r"(?:must|should|need to) (?:be )?(?:book|request|reserve|arrange)\w* .{0,55}\bin advance|"
    r"(?:réservation|reserva|prenotazione) (?:préalable |previa |anticipata )?(?:obligatoire|obligatoria|obbligatoria))\b", re.I)
TRANSPORT = re.compile(r"\b(?:trains?|buses|shuttle|assistance|boarding|wheelchair|accessible|travel|mobility|station|"
                       r"zug|züge|ersatzzügen?|zustieg|einstieg|umstieg|fahrgäste|bahn|lift|aufzug|service|voyage|trajet)\b", re.I)
STAIRS = re.compile(
    r"\b(?:lift|elevator|ascensor|ascenseur|elevador|aufzug)\b.{0,150}\b"
    r"(?:must|have to|need to|only|tendr[áa]\w* que|hay que|deber[áa]\w*|devez|müssen|obrigatóri\w*)\b"
    r".{0,100}\b(?:stairs?|steps|staircase|escaleras?|escaliers?|escadas?|treppe\w*)\b", re.I)
NEGATIVE = re.compile(r"\b(?:no (?:need|assistance)|not (?:required|necessary|needed)|"
                      r"do not|don't|nicht (?:nötig|erforderlich)|keine|sin necesidad|optional)\b", re.I)
HEADING = re.compile(r"(?m)^[ \t]*(?:(?:\d+|[A-Z])\s*호선|(?:line|ligne|línea|linie)\s*[\w-]{1,6})\s*:")
BRANCH = re.compile(r"(?im)^[ \t]*(?:option|route|itinéraire|alternativa|opción)\s+(?:\d+|[a-z])\s*:?\s*$")


def short_step(body, offset, row):
    hit = KR_UNIT.search(body)
    if not hit or (KR_BLOCK.search(body) or OTHER_PURPOSE.search(body) or cr.CARGO_TASK.search(body)
                   or cr.RANGE.search(body) or cr.OTHER.search(body) or KR_UNIT.search(body, hit.end())):
        return
    before, after = body[:hit.start()], body[hit.end():]
    if re.search(r"(?:[-~～–—/]|\d[.:])\s*$", before):
        return
    noun = re.match(rf"\s*{CABIN}", after)
    if noun:
        after = after[noun.end():]
    elif not re.search(rf"{CABIN}\s*$", before):
        return
    if not cr.INFO.search(after) and KR_USE.match(after):
        offer(row, printed(hit, offset))


def sections(value, row, mark):
    for pattern in (HEADING, BRANCH):
        heads = list(pattern.finditer(value))
        if not heads or (pattern is BRANCH and len(heads) < 2):
            continue
        for i, head in enumerate(heads):
            stop = min(head.end()+400, heads[i+1].start() if i+1 < len(heads) else len(value))
            part = value[head.end():stop]
            boundary = re.search(r"\n[ \t]*\r?\n|\||[?？]", part)
            end = head.end() + (boundary.start() if boundary else len(part))
            if any(head.end() <= row["evidence"][code][0] < end for code in row["model"]):
                mark(head.start(), end)


def apply(text, row):
    value = text.translate(cr.WIDE).replace("\u00a0", " ")

    def mark(left, right):
        while right > left and value[right-1].isspace():
            right -= 1
        if left >= right or any(a < right and b > left for a, b in row["condition_spans"]):
            return
        ids = sorted(code for code in row["model"] if left <= row["evidence"][code][0] < right)
        guard(row, [left, right], ids)

    start, prev = 0, None
    # Keep common abbreviations and inter-letter dots in hostnames inside
    # the clause. Preserve the original characters for offsets.
    stops = [m.end() for m in STOP.finditer(value) if not (
        m[0] == "." and (re.search(r"\b(?:bzw|ca|ggf|inkl|approx|tel|e\.g|i\.e)\.$",
                                  value[max(0, m.start()-8):m.end()], re.I)
                         or value[m.start()-1:m.start()].isalpha() and
                         value[m.end():m.end()+1].islower()))]
    for end in stops + [len(value)]:
        body = value[start:end].strip()
        left, start = start + len(value[start:end]) - len(value[start:end].lstrip()), end
        if not body:
            continue
        if len(body) > 400 or any(p in body for p in "?？|;") or NEGATIVE.search(body) or (
                left and value[left-1] == "|"):
            prev = None
            continue
        short_step(body, left, row)
        need = NEED.search(body) or AUDIENCE.search(body) or PEOPLE.search(body)
        act = SERVICE.search(body)
        booking = RESERVE.search(body)
        if need and act or booking and TRANSPORT.search(body) or STAIRS.search(body):
            mark(left, end)
        elif prev and REFER.match(body) and (act or booking):
            a, b, earlier_need = prev
            gap = value[b:left]
            explicit = re.match(r"(?:affected|these|those|betroffene)\s", body, re.I)
            if (left - b <= 3 and gap.count("\n") <= int(bool(explicit)) and
                    (earlier_need or booking and TRANSPORT.search(value[a:b]))):
                mark(a, end)
        prev = (left, end, bool(need)) if body.endswith(".") else None
    sections(value, row, mark)
    row["model"].sort()
    row["condition_spans"].sort()
    return row
