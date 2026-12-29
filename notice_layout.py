"""Resolve equipment roles in short tables and eligibility in adjacent sentences.

Every extracted unit and location retains an offset into the source. Never expand
ranges, transfer a table header across prose, or turn a location into a lift ID.
"""
import re

import passenger_context as ctx
import passenger_scope as scope
from passenger_scope import access


HEADER = re.compile(
    r"(?P<goods>(?:荷物|貨物|搬入|搬出入|荷捌き)専?用エレベーター?(?:案内|一覧|仕様)?|"
    r"(?:freight|goods|cargo|delivery)[ -](?:elevators?|lifts?))"
    r"|(?P<staff>(?:従業員|作業員|職員|スタッフ|業者)専?用エレベーター?(?:案内|一覧)?|"
    r"(?:staff|employees?|contractors?)(?:[- ]only)? (?:lifts?|elevators?))", re.I)
ROW_ID = re.compile(r"(?P<jp>\d{1,5})\s*号機|(?:lift|elevator)\s+#?(?P<en>[A-Z]{0,4}\d{1,5})\b", re.I)
SEP = re.compile(r"[\s|・、,／&]+")
DETAIL = re.compile(r"(?:積載量|定員|寸法|かご内|カゴ内|capacity\b)|"
                    r"[^。？！\d]{0,28}\s*\d+\s*(?:台|トン|kg)\s*$", re.I)
MEASURE = re.compile(r"(?:\s*[（(][^（）()\n]{1,60}[）)])?"
                     r"\s*(?:[B地下]*\d+\s*階(?:\s*[～~–－-]\s*\d+\s*階)?)?\s*$")
# A failure record can have a row number, an equipment label and then an ID.
JP_FAULT = re.compile(r"^(?:\d{1,2}\s+)?(?:故障した|故障中の|運転停止中の|停止中の)"
                      r"エレベーター?\s*[:：|]?\s*(\d{1,5})\s*号機"
                      r"(?:\s*[（(][^）)]{1,65}[）)])?$")
COMMAND_ID = re.compile(rf"^(?:please\s+)?(?:use|take|ride)\s+(?:the\s+)?(?:lift|elevator)\s+"
                        rf"#?({access.CODE})\s*[.!]?$", re.I)


def table_row(line, offset):
    """Only explicit equipment cells qualify. Reject partial ranges and prose."""
    pairs, cursor = [], 0
    for hit in ROW_ID.finditer(line):
        if hit.start() != cursor and not SEP.fullmatch(line[cursor:hit.start()]):
            return []
        idx = hit.lastgroup
        pairs.append((access.key(hit[idx]), access.absolute(offset, hit.span(idx))))
        cursor = hit.end()
    return pairs if MEASURE.fullmatch(line[cursor:]) else []


def tables(plain, data, record):
    role = None
    after_table = False
    for hit in re.finditer(r"[^\n]*\n|[^\n]+$", plain):
        line = hit[0].strip()
        start = hit.start() + len(hit[0]) - len(hit[0].lstrip())
        label = HEADER.fullmatch(line.partition("|")[0].strip().rstrip("：:"))
        if label:
            after_table = False
            role = label.lastgroup
            if "|" not in line:
                continue
            cells = line.partition("|")[2].lstrip()
            pairs = table_row(cells, start + len(line) - len(cells))
            if pairs:
                scope.separate(data, role, pairs, [start, start + len(line)])
            continue
        if role:
            pairs = table_row(line, start)
            if pairs:
                scope.separate(data, role, pairs, [start, start + len(line)])
                continue
            if re.fullmatch(r"\d+\s*(?:号機)?\s*[～~–－-]\s*\d+号機", line):
                continue  # Keep table context without manufacturing IDs from a range.
            if DETAIL.match(line) and not re.search(r"エレベータ|lift|elevator", line, re.I):
                continue
            after_table = not line
            role = None
        if not line:
            continue
        fault = JP_FAULT.fullmatch(line)
        if fault:
            record(data, fault[1], access.absolute(start, fault.span(1)))
        # A separate paragraph can contain a passenger instruction even when
        # a preceding table obscured it in the document-level classifier.
        if after_table:
            after_table = False
            command = COMMAND_ID.fullmatch(line)
            if command:
                scope.suggest(data, [(access.key(command[1]), access.absolute(start, command.span(1)))])


# Distinguish direct advice from an interval, an example, a denial or a premise.
ZH_LIST = re.compile(r"(?:建議|建议|請|请)(?:改|轉|转)?(?:搭乘|改乘|乘坐|使用|搭|用|乘)"
                     r"(?:[\u4e00-\u9fff]{0,6}(?:大廳|大厅|門廳|门厅|入口|出口|電梯廳|电梯厅))?"
                     r"\s*(?P<ids>\d{1,5}(?:\s*[號号])?(?:\s*[、,，或和及與与]\s*\d{1,5}"
                     r"(?:\s*[號号])?){0,7})\s*(?:電梯|电梯|升降機|升降机)")
ZH_LIMIT = re.compile(r"(?:須|须|需|限)(?:出示|持有?|使用|憑|凭|刷)[^。，,]{0,15}(?:卡|證|证)|"
                      r"(?:由|受)[^。，,]{1,16}(?:管控|管制|管理)[^。]{0,40}\d+\s*(?:時|时|點|点|:)")
ZH_REJECT = re.compile(r"不建議|不建议|並非|并非|假設|假设|例如|如果|可能|若|假如|是否|切勿|禁止|請勿|请勿|不得")
ZH_TOKEN = re.compile(r"(?<!\d)(\d{1,5})\s*[號号]\s*(?:電梯|电梯|升降機|升降机)")
KO_APPROACH = re.compile(r"(?:자가용|차량|자동차|대중교통|지하철|버스|도보)\s*(?:으로\s*)?"
                         r"(?:이용|방문|이동|오실|오시는)\s*(?:시|경우|때)")
BADGE = re.compile(r"\b(?:must|need to|are required to)\s+(?:present|show|obtain|carry|request|apply for|have|swipe)"
                   r"\b[^.;]{0,35}\b(?:pass|permit|card|badge)\b|\b(?:with|by presenting)\s+"
                   r"(?:a |an )?(?:valid |visitor |entry |access |security |staff |elevator |lift ){1,3}"
                   r"(?:pass|card|badge|permit)\b|\bapply for (?:a|an) (?:elevator|lift|access) pass\b", re.I)
PARK = re.compile(r"\b(?:if|when)\s+you\s+(?:park|arrive|enter|come|exit)\b", re.I)
NEXT = re.compile(r"^(?:please |then )?(?:take|use|ride)\s+(?:the )?(?:lift|elevator)\b", re.I)


def local_ids(data, start, end):
    return sorted(ctx.suggested_here(data, (start, end)))


def chinese(s, start, span, data):
    if ZH_LIMIT.search(s):
        # A standalone access policy sets no destination.
        if not ZH_LIST.search(s):
            scope.unasserted(data, [(m[1], access.absolute(start, m.span(1))) for m in ZH_TOKEN.finditer(s)])
        access.guard(data, span, local_ids(data, *span))
    for m in ZH_LIST.finditer(s):
        if not re.search("[號号]", m["ids"]):
            continue
        pairs = [(n[0], access.absolute(start + m.start("ids"), n.span()))
                 for n in re.finditer(r"\d+", m["ids"])]
        # A concrete, already guarded single redirection can follow a
        # hypothetical closure. Never extend that permission to a whole list.
        if (len(pairs) == 1 and m[0].startswith(("請改", "请改"))
                and any(pairs[0][0] in q["ids"] and q["span"] == span for q in data.get("qualified", []))
                and not scope.NEGATIVE.search(s[m.start():])):
            continue
        if ZH_REJECT.search(s[:m.start()+2]) or scope.NEGATIVE.search(s[m.start():]):
            scope.unasserted(data, pairs)
            continue
        if (ctx.RESTRICTION.search(s) or scope.PRIVATE.search(s) or scope.FREIGHT.search(s)
                or re.search(r"故障|運休|检修|檢修|取消|停駛|暂停|停用", s[m.start():])
                or re.match(r"\s*(?:[~～–—-]|(?:至|到)\s*\d+\s*[号號])", s[m.end():])):
            continue
        scope.suggest(data, pairs)


PLACE = re.compile(r"\s+(?:at|in|inside|by|near|beside|outside|next to)\s+(?:the\s+)?"
                   r"(?P<place>(?:(?:main|upper|lower|east|west|north|south|entrance|reception|station)\s+)?"
                   r"(?:lobby|foyer|atrium|vestibule|reception area)|"
                   r"(?:(?:main|upper|lower|central)\s+)?(?-i:(?:[A-Z][\w’'-]+\s+){1,5})"
                   r"(?:building|annex|centre|center|terminal|hall|pavilion))\b", re.I)
ITALIAN = re.compile(r"(?i:\b(?:utilizzare|utilizzate|usare|prendere|servirsi)\s+(?:dell['’]|l['’])?"
                     r"ascensore\s+)(?P<place>(?i:lato\s+(?:via|viale|piazza|corso|largo))"
                     r"(?:\s+[A-ZÀ-Ü][\w'-]+){1,5})\b")
IT_VETO = re.compile(r"\b(?:non|senza|anziché|invece|vietato|chiuso|guasto|inagibile|fuori servizio|"
                     r"qualora|ipotesi|riservato|esclusivo)\b", re.I)
IT_LIMIT = re.compile(r"\b(?:solo se|con assistenza|esclusivamente|previa|solo per|accompagnat[iaeo])\b", re.I)
SITE_TAIL = re.compile(r"\s+(?:at|on|near|by|beside|next to|opposite)\s+(?:the\s+)?"
                       rf"(?:platforms?|gates?|tracks?|exits?)\s+{access.TAGS}", re.I)


def point(data, match, start, span, restricted):
    pos = access.absolute(start, match.span("place"))
    tail = SITE_TAIL.match(match.string, match.end())
    if tail:
        pos[1] = start + tail.end()
    sites = data.setdefault("access_points", [])
    if any(p["place"][0] <= pos[0] and p["place"][1] >= pos[1] for p in sites):
        return
    if restricted:
        access.guard(data, span, [])
    sites[:] = [p for p in sites if pos[1] <= p["place"][0] or pos[0] >= p["place"][1]]
    printed = match.string[pos[0] - start:pos[1] - start]
    sites.append(dict(place=pos, span=span, restriction=restricted, key=" ".join(printed.casefold().split())))


def english(s, start, span, data):
    for action in access.COMMAND.finditer(s):
        m = PLACE.match(s, action.end())
        if not m or re.match(r"\s*(?:[-/–—]|\d)", s[m.end():]):
            continue
        left = s[:action.start()]
        if (scope.BLOCK.search(left) or scope.NO_ACTION.search(left) or scope.PREMISE.search(left)
                or access.DANGER.search(s[action.start():]) or scope.LOAD.search(s) or scope.STAFF.search(s)):
            continue
        limited = bool(access.CUE.search(s) or access.AUDIENCE.search(s) or scope.ASSIST.search(s)
                       or BADGE.search(s))
        point(data, m, start, span, limited)


# Only standalone, affirmative clauses. A status, a comparison or an
# instruction about a platform is insufficient to recommend a unit.
UNIT = r"(?:(?:n[º°]|no|nr|numer)\s+)?(?P<id>[a-z]{0,4}\d{1,5}[a-z]?)"
EU_USE = re.compile(r"(?:por favor,?\s+)?(?:(?:utilice|utilicen|use|utilizar|usar|tome)\s+"
                    r"(?:el\s+)?ascensor|(?:utilize|utilizem|use|usar)\s+(?:o\s+)?elevador|"
                    r"(?:prosimy\s+)?(?:korzystać|skorzystać)\s+z\s+windy)"
                    rf"\s+{UNIT}(?:\s+(?:en su lugar|em alternativa))?", re.I)
EU_DOWN = re.compile(r"(?:el\s+|o\s+|l['’])?(?:ascensor|elevador|ascenseur|winda|aufzug)\s+"
                     rf"{UNIT}\s+(?:(?:está|est|jest|ist)\s+)?(?:fuera de servicio|fora de serviço|"
                     r"en panne|hors service|nieczynna|defekt)", re.I)
ASIAN_DOWN = re.compile(r"(?P<id>\d{1,5})\s*(?:号機のエレベーター?は(?:運転)?停止中(?:です)?|"
                        r"호기\s*(?:엘리베이터|승강기)\s*(?:운행\s*)?(?:중단|정지|고장))")


def apply(text, data, record):
    plain = text.translate(scope.WIDE).replace("\u00a0", " ")
    if "\n" in plain or "エレベータ" in plain:
        tables(plain, data, record)
    previous = None
    for s, start, span in ctx.excerpts(text):
        direction = EU_USE.fullmatch(s)
        if direction:
            scope.suggest(data, [(access.key(direction["id"]), access.absolute(start, direction.span("id")))])
        outage = EU_DOWN.fullmatch(s) or ASIAN_DOWN.fullmatch(s)
        if outage:
            record(data, access.key(outage["id"]), access.absolute(start, outage.span("id")))
        if re.search(r"電梯|电梯|升降機|升降机", s):
            chinese(s, start, span, data)
        if KO_APPROACH.search(s) or (PARK.search(s) and scope.EN.search(s)):
            ids = local_ids(data, *span)
            if ids:
                access.guard(data, span, ids)
        if scope.EN.search(s):
            english(s, start, span, data)
        if not IT_VETO.search(s):
            for m in ITALIAN.finditer(s):
                point(data, m, start, span, bool(IT_LIMIT.search(s)))
        if BADGE.search(s) and scope.EN.search(s) and not scope.NO_ACTION.search(s):
            access.guard(data, span, local_ids(data, *span))
        if previous:
            prior, first, end = previous
            gap = plain[end:start].strip()
            if gap in (".", "!") and "\n" not in plain[end:start]:
                if (NEXT.match(s) and scope.EN.search(prior)
                        and (PARK.search(prior) or BADGE.search(prior))):
                    ids = local_ids(data, *span)
                    if ids:
                        access.guard(data, [first, span[1]], ids)
                if (scope.EN.search(prior) and BADGE.search(s) and not scope.NO_ACTION.search(s)
                        and not local_ids(data, *span)
                        and (scope.EN.search(s) or scope.STAFF.search(prior) or local_ids(data, first, end))):
                    access.guard(data, [first, span[1]], local_ids(data, first, end))
        previous = s, start, span[1]
    data["model"].sort()
    data["condition_spans"].sort()
    for hit in data["affected"]:
        if hit["id"] in data["model"]:
            record(data, hit["id"], hit["span"])
