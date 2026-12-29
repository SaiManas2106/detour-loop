"""Read bounded passenger commands in free text. Never translate or renumber the evidence."""
import re

import clause_reader as cr
from access_evidence import absolute, guard, key
from access_instructions import ACTION, NEED

# Delimit sentences without splitting a number marker (Nr. 2, n.º 2) or an
# ordinal floor. Keep the text length invariant for literal evidence.
STOP = re.compile(r"[\n;!?。！？；|]|(?<!\bbzgl)(?<!\bnr)(?<!\bn)(?<!\bno)(?<!\d)\.(?!\d)|(?<=\d)\.(?!\s*(?:Stock|Etage|OG)\b|\d)", re.I)
NOUN = r"(?:ascensor(?:es|e|i)?|ascenseurs?|elevador(?:es)?|aufz(?:ug|üge)|fahrst(?:uhl|ühle)|lift(?:en)?|wind[ęąy])"
VERB = (r"(?:utili[cz](?:e|a|en|em|ar|ez|zate)|utilis(?:er|ez)|tom(?:e|en|ar)|pegue(?:m)?|"
        r"us(?:a|e|en|em|ar)|prend(?:re|ete)|prenez|emprunt(?:ez|er)|"
        r"(?:benutzen|nutzen|nehmen|verwenden)(?: sie)?(?: bitte)?|neem|gebruik|"
        r"skorzystaj(?:cie)? z|wjedź)")
ART = r"(?:(?:el|los|o|os|il|gli|les?|la|den|die|dem|de|einen|dell) |l['’])?"
MARK = r"(?:n(?:r|o)?\.?[º°ᵒ]?|num(?:ero|éro)|número|#|№)"
JOIN = r"\s*(?:,|&|\b(?:e|y|o|ou|et|und|oder|en|of|i|lub)\b)\s*"
# A lift in a German imperative may also precede its verb.
GROUP = re.compile(rf"\b(?:(?P<verb>{VERB})\s+{ART})?(?P<noun>{NOUN})\s+(?P<mark>{MARK}\s*)?"
                   rf"(?P<ids>{cr.UNIT}(?:{JOIN}{cr.UNIT}){{0,9}})(?!\w)", re.I)
AFTER = re.compile(r"\s+(?:bitte\s+)?(?:benutzen|nehmen|nutzen|verwenden)\b", re.I)
BAD_END = re.compile(r"\s*(?:[-–—~/+:ºª°]|\.\d|,\s*\d|\b(?:a|au|al|até|bis|to)\s+\d|"
                     r"\b(?:minutos?|pessoas|personas|personnes|personen|etagen?|pisos?|plantas?|andar(?:es)?|"
                     r"stock|floors?|étages?|kg|metros?|m|h|horas?|uhr|mal|veces|fois|stunden)\b)", re.I)
BLOCK = re.compile(
    r"\b(?:no|non|ne|pas|nunca|não|sem|evite\w*|prohib\w*|interdit\w*|vietat\w*|kein\w*|nicht|"
    r"nie|geen|niet|avoid|never|not|out of service|fuera de servicio|fora de servi[çc]o|hors service|"
    r"hors d['’]usage|außer betrieb|ausser betrieb|defekt|gesperrt|wartung|"
    r"aver[ií]\w*|cerrad\w*|fermé\w*|fechad\w*|guasto|indispon\w*|manuten\w*|"
    r"panne|obras|travaux|staff|delivery|deliveries|freight|cargo|cargas?|mercanc[ií]as|"
    r"mercadorias|marchandises|personal\w*|personnel|empregados|funcionários|servi[çc]o|"
    r"dienst\w*|mitarbeiter\w*|waren|lasten|privat\w*|privad\w*|privé\w*|pendiente)\b|"
    r"\bn['’](?=[a-z])|[?？]", re.I)
LIMIT = re.compile(r"\b(?:si|se|solo|sólo|somente|apenas|uniquement|seulement|nur|wenn|falls|"
                   r"alleen|als|durante|pendant|während|z wyjątkiem)\b", re.I)
AUDIENCE = re.compile(
    r"\b(?:con discapacidad(?:es)?|com defici[êe]ncia|mobilidade reduzida|silla de ruedas|cadeira de rodas|"
    r"pessoas com mobilidade condicionada|personnes handicapées|pmr|persone con disabilità|"
    r"mobilitätseingeschränkt\w*|gehbehindert\w*|rollstuhl\w*|rolstoel\w*|"
    r"with disabilities|wheel chair(?:s)?|would like (?:some )?assistance|"
    r"(?:unable|cannot|difficulty) (?:to )?(?:use|using|climb|climbing|navigating) (?:the )?stairways?)\b", re.I)
HELP = re.compile(
    r"\b(?:wait at|contact|arrange|(?:buses|shuttles?|taxis?) will (?:run|provide|serve)|"
    r"cross (?:the )?tracks|(?:tomar|usar|acceder|utilizar|apanhar|emprunter|joindre|"
    r"prendere|contattare|wenden|umsteigen|anmelden|buchen|bellen|neem|gebruik))\b", re.I)
PURPOSE = re.compile(r"\b(?:para (?:el |a |as |o |os )?(?:cargas?|entregas|mercancías|mercadorias)|"
                     r"pour (?:les |des |la )?(?:livraisons|marchandises)|für (?:die )?(?:waren|lieferungen))\b", re.I)
FAULT = re.compile(r"\s+(?:(?:est[aá]|están|estão|est|sont|ist|sind|è)\s+)?"
                   r"(?:fuera de servicio|fora de serviço|hors service|en panne|außer betrieb|"
                   r"defekt|gesperrt|guasto|cerrad[oa]s?|fechad[oa]s?|fermé[e]?s?)\b", re.I)
UNCERTAIN = re.compile(r"\b(?:si|se|falls|wenn|no|não|non|pas|nicht|kein\w*|ne|sera|será|wird|war)\b", re.I)
KR_NOUN = re.compile(r"승강기|엘리베이터")
KR_UNIT = re.compile(rf"(?<![a-z0-9])(?P<ids>{cr.UNIT}(?:\s*(?:·|,|및|와|과|또는)\s*{cr.UNIT}){{0,8}})\s*호기", re.I)
KR_JOIN = re.compile(r"\s*(?:와|과|및|또는|,|·)\s*")
KR_RIDE = re.compile(r"\s*(?:\([^()\n]{1,25}\))?\s*(?:[을를도]|또는\s*에스컬레이터[를을]?)?\s*"
                     r"(?:이용(?:해|하|할|\s*바랍)|탑승(?:해|하|할)|타고|타세요)")
KR_STOP = re.compile(r"^\s*(?:[이가은는을를]\s*)?(?:[가-힣][가-힣 ]{0,17})?(?:운행|사용|이용)\s*[을를이가]?\s*"
                     r"(?:중단|정지|중지|불가)(?!\s*하지)")
KR_BLOCK = re.compile(r"직원|전용|금지|점검|고장|공사|수리|보수|중단|정지|중지|불가|폐쇄|않|마세요|말고|"
                      r"하지|금합니다|[?？]|화물|운반|작업|관계자|관리자|비상용|운휴")
KR_LIMIT = re.compile(r"\d+\s*번\s*(?:출구|입구)\s*(?::|에서|이용 시)|(?:짝수|홀수|저|고)층\s*(?:운행\s*)?전용|층만|에 한해")
STAIRS = re.compile(r"\b(?:stairs?|stairway|staircase)\b[^.!?\n]{0,90}\b(?:closed|blocked|unavailable)\b", re.I)
DETOUR = re.compile(r"\s*(?:please\s+)?(?:use|take)\s+(?:the\s+)?(?:lift|elevator)\b", re.I)
FLOORS = re.compile(r"[ \t]*\([^()\n]{0,30}층\s*(?:운행\s*)?전용\)")


def printed(hit, offset):
    start = offset + hit.start("ids")
    return [(key(token[0]), absolute(start, token.span())) for token in cr.TOKEN.finditer(hit["ids"])]


def offer(row, pairs):
    blocked = {item["id"] for name in ("staff", "goods", "excluded", "affected", "maintenance",
                                      "warnings", "review_only") for item in row.get(name, []) if "id" in item}
    for code, span in pairs:
        if code not in blocked and code not in row["model"]:
            cr.emit(row, None, [(code, span)], "ride", span, False)


def korean(body, offset, row, record, context):
    hits = list(KR_UNIT.finditer(body))
    if not hits or not KR_NOUN.search(context + body) or cr.CARGO_TASK.search(body) or cr.RANGE.search(body):
        return False
    if any(not KR_JOIN.fullmatch(body[a.end():b.start()]) for a, b in zip(hits, hits[1:])):
        return False
    prefix, tail = body[:hits[0].start()], body[hits[-1].end():]
    if cr.OTHER.search(prefix) or re.search(r"[~–—/-]\s*$", prefix) or cr.RANGE_TAIL.match(tail):
        return False
    pairs = [p for h in hits for p in printed(h, offset)]
    if KR_STOP.match(tail) and not re.search(r"아니|않|취소|철회|해제|재개|경우|[?？]", body):
        for code, span in pairs:
            record(row, code, span)
    if KR_RIDE.match(tail) and not KR_BLOCK.search(body):
        offer(row, pairs)
    return bool(KR_LIMIT.search(body))


def latin(body, offset, row, record):
    ride = False
    for hit in GROUP.finditer(body):
        tail = body[hit.end():]
        if hit["noun"].lower().startswith("lift") and (hit["verb"] or "").lower() not in ("neem", "gebruik"):
            continue  # Leave English aliases and their local scope with the existing parser.
        pairs = printed(hit, offset)
        if BAD_END.match(tail):
            continue
        if not hit["mark"] and any(re.fullmatch(r"(?:19|20)\d\d", code) for code, _ in pairs):
            cr.unasserted(row, pairs)
            continue
        if FAULT.match(tail) and not UNCERTAIN.search(body):
            cr.emit(row, record, pairs, "closed", absolute(offset, hit.span()), False)
            continue
        if not (hit["verb"] or AFTER.match(tail)):
            continue
        if PURPOSE.match(tail.lstrip()):
            cr.emit(row, record, pairs, "goods", absolute(offset, hit.span()), False)
            continue
        if BLOCK.search(body):
            continue
        offer(row, pairs)
        ride = True
    return ride


def apply(text, row, record):
    value = text.translate(cr.WIDE).replace("\u00a0", " ")
    start = 0
    for end in [m.end() for m in STOP.finditer(value)] + [len(value)]:
        left, start = start, end
        body = value[left:end].rstrip(";\n|")
        if not body.strip() or len(body) > 400 or any(s in body for s in ("?", "？")):
            continue
        context = re.split(r"\n\s*\n|\|", value[max(0, left-160):left])[-1]
        limited = korean(body, left, row, record, context)
        ride = latin(body, left, row, record)
        need = AUDIENCE.search(body) or NEED.search(body)
        right = left + len(body)
        # A parenthetical service qualifier can immediately follow a stop.
        floors = FLOORS.match(value, end)
        if floors and KR_UNIT.search(body) and KR_RIDE.search(body):
            limited, right = True, floors.end()
        if DETOUR.match(body):
            last = re.search(r"[^.!?\n]+[.!]\s*$", context)
            if last and STAIRS.search(last[0]):
                limited, left = True, left - len(last[0])
        if not (limited or ride and LIMIT.search(body) or
                need and (ride or ACTION.search(body) or HELP.search(body))):
            continue
        left += len(value[left:right]) - len(value[left:right].lstrip())
        ids = sorted(code for code in row["model"] if left <= row["evidence"][code][0] < right)
        if not any(a < right and b > left for a, b in row["condition_spans"]):
            guard(row, [left, right], ids)
    row["condition_spans"].sort()
    row["model"].sort()
    return row
