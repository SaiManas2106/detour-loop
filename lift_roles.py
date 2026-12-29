"""Resolve roles from the words governing each printed lift or group.

These rules refine the local reader in place. Edits are anchored to the exact
occurrence, so a later passenger instruction can refer to the same equipment.
"""
import re

import notice_layout as layout
from notice_layout import access, ctx, scope

DIGIT = r"\d{1,5}"
JP_ID = rf"(?:[A-Za-z]{{1,4}}-?)?{DIGIT}"
JP_SEP = r"\s*(?:・|、|,|及び|および|と)\s*"
JP_UNITS = re.compile(rf"(?<![A-Za-z0-9])(?P<ids>{JP_ID}(?:{JP_SEP}{JP_ID}){{0,9}})\s*号機")
JP_CARGO = re.compile(r"(?:搬出入|搬入|搬出|荷物|貨物|資材|荷捌き?)(?:専用|優先|用)?"
                      r"(?:の)?エレベーター?\s*[(（]?\s*$|"
                      r"(?:台車|運搬|搬入|搬出)[^。]{0,20}(?:は|場合|際)[、,]\s*$")
JP_RANGE = re.compile(rf"(?<!\d){JP_ID}\s*(?:号機)?\s*(?:~|～|–|—|-|から)\s*{JP_ID}\s*号機")
JP_UNAVAILABLE = re.compile(r"(?:が|は|の)?(?:ご)?(?:使用|利用|運転|運行)(?:が|は)?(?:できません|出来ません|不可|停止中|休止中)")
JP_REPORT = re.compile(r"(?:の(?:改修|更新|撤去|点検)工事|をご利用いただいて|"
                       r"(?:が|は)(?:使用|利用)(?:が)?できます)")
JP_OTHER = re.compile(r"方は(?:もう一台|別|他)のエレベーター?をご利用")
JP_PASSENGERS = re.compile(r"お客様|旅客|乗客|車いす|車椅子|一般の方|来場者")


def entries(hit, offset, pattern=JP_ID):
    offset += hit.start("ids")
    return [(access.key(n[0]), access.absolute(offset, n.span()))
            for n in re.finditer(pattern, hit["ids"])]


def japanese(s, start, span, data, record):
    ranges = [m.span() for m in JP_RANGE.finditer(s)]
    for left, right in ranges:
        # Even one endpoint can otherwise survive as a spurious recommendation.
        area = [start + left, start + right]
        scope.unasserted(data, [(k, data["evidence"][k]) for k in ctx.suggested_here(data, area)])
    for m in JP_UNITS.finditer(s):
        if any(a < m.end() and m.start() < b for a, b in ranges):
            continue
        left, right = s[:m.start()], s[m.end():]
        pairs = entries(m, start)
        if JP_UNAVAILABLE.match(right):
            scope.unasserted(data, pairs)
            if not re.search("場合|もし|予定|可能性", s):
                for code, pos in pairs:
                    record(data, code, pos)
        elif JP_REPORT.match(right):
            scope.unasserted(data, pairs)
        elif JP_CARGO.search(left) and not JP_PASSENGERS.search(s):
            existing = [i["span"] for i in data.get("goods", [])]
            pending = [(code, pos) for code, pos in pairs if pos not in existing]
            if pending:
                scope.separate(data, "goods", pending, [start + m.start(), start + m.end()])
    if JP_OTHER.search(s):
        access.guard(data, span, [])


KO_LIFT = r"(?:엘리베이터|승강기)"
KO_ID = rf"{KO_LIFT}\s*(?P<id>{DIGIT})\s*호기"
KO_CLOSED = re.compile(rf"^(?:운행\s*)?(?:정지|중단|중지)\s*대상\s*[:：]?\s*[^:;]{{0,28}}?{KO_ID}$")
KO_USE = re.compile(rf"(?:(?P<when>(?:운행\s*)?(?:정지|중지|중단|공사|점검)\s*(?:기간\s*(?:중|동안)|중))\s*)?"
                    rf"{KO_ID}(?:\s*(?:및|또는|와|과)\s*계단)?\s*[을를]?\s*"
                    r"(?:이용|사용)\s*(?:해\s*주세요|하여\s*주시기\s*바랍니다|하시기\s*바랍니다|하십시오)")
ZH_CLOSED = re.compile(rf"(?:暂停使用|暫停使用|关闭|關閉|停用)\s*(?P<id>{DIGIT})\s*[号號](?:電梯|电梯|直梯|升降機|升降机)$")
ZH_DIRECT = re.compile(rf"(?:请|請|需|須|须)(?:出站[后後])?(?:搭乘|改乘|乘坐|使用)"
                       rf"(?:{DIGIT}[号號](?:扶梯|電扶梯)或)?(?P<id>{DIGIT})[号號]直梯")
ZH_STOP = re.compile(r"(?:关闭|關閉|停用|暂停使用|暫停使用)[^，,。]{0,35}(?:電梯|电梯|直梯|升降機|升降机)$")


def directions(s, start, data, record):
    """Split an actual shutdown from a subsequent redirection, never a premise."""
    if layout.ZH_REJECT.search(s) or scope.FREIGHT.search(s) or scope.PRIVATE.search(s):
        return
    for m in ZH_DIRECT.finditer(s):
        if not scope.NEGATIVE.search(s[m.end():]) and not ctx.RESTRICTION.search(s):
            scope.suggest(data, [(m["id"], access.absolute(start, m.span("id")))])
    for sep in re.finditer("[，,]", s):
        left, right = s[:sep.start()], s[sep.end():]
        if not ZH_STOP.search(left) or not layout.ZH_LIST.search(right):
            continue
        closed = ZH_CLOSED.search(left)
        if closed:
            record(data, closed["id"], access.absolute(start, closed.span("id")))
        pos = start + sep.end()
        layout.chinese(right, pos, [pos, start + len(s)], data)
        break


WORK_DIRECTION = re.compile(rf"^{scope.WORKERS}\s+(?:(?:must|may|should|can|are to)\s+)?(?:only\s+)?"
                            r"(?:use|take|ride)\s+(?:the\s+)?(?:commercial|service|designated|staff|goods)\s+"
                            r"(?:lifts?|elevators?)\b", re.I)
ROLE_HEADING = re.compile(rf"(?P<staff>{scope.WORKERS}(?:[- ]only)?)|"
                          r"(?P<goods>freight|goods|deliveries|cargo)(?:[- ]only)?", re.I)
ONGOING = re.compile(r"\b(?:ongoing|underway|in progress|are due to be completed|has begun)\b", re.I)
BOOKING = re.compile(r"\b(?:lifts?|elevators?)\b[^.]{0,40}\b(?:must|should|need to|have to)\s+be\s+"
                     r"(?:booked|reserved)\b", re.I)
UNIT = rf"(?:lift|elevator)\s+(?P<id>{DIGIT})"
ALIAS = rf"\s*[(（](?P<alias>L(?P=id))[）)]"
NAME = r"(?-i:[A-Z][\w'-]*(?:\s+[A-Z][\w'-]*){0,3})\s+(?:block|wing|building|tower|annex)"
NUMBERED = re.compile(rf"\b(?:use|take|ride)\s+(?:the\s+)?{UNIT}(?:{ALIAS})?"
                      rf"(?:\s+(?:in|inside|at)\s+(?:the\s+)?(?P<place>{NAME}))?(?![\w/-])", re.I)
PAREN = re.compile(rf"\s+[(（]{NAME}[)）]", re.I)
REPLACED = re.compile(rf"^{UNIT}(?:{ALIAS})?(?: at [^.;]{{1,60}})? will be replaced\b", re.I)
CLOSED = re.compile(r"\bthe (?:lift|elevator) will be out of service\b", re.I)
DEMOLITION = re.compile(rf"^(?:demolition|removal) (?:work[s]? )?(?:of|to) {UNIT}\b", re.I)


def english(s, start, span, data):
    if WORK_DIRECTION.match(s) and not scope.PUBLIC.search(s):
        for _, _, pairs in scope.units(s, start):
            scope.separate(data, "staff", pairs, span)
    if BOOKING.search(s):
        access.guard(data, span, layout.local_ids(data, *span))
    for point in data.get("access_points", []):
        a, b = point["place"]
        if start <= a < b <= span[1]:
            extra = PAREN.match(s, b - start)
            if extra:
                point["place"][1] = start + extra.end()
                point["key"] = " ".join(s[a - start:extra.end()].casefold().split())
    for m in NUMBERED.finditer(s):
        ids = layout.local_ids(data, *span)
        alias = m["alias"] and m["alias"].upper()
        # Preserve a printed agency identifier such as L07. It is unsafe to
        # discard its prefix based on numeric similarity alone.
        key, field = (alias, "alias") if alias in ids else (m["id"], "id")
        if (m["place"] and key in ids
                and data["evidence"][key] == access.absolute(start, m.span(field))):
            restricted = any(q["span"] == span for q in data.get("qualified", []))
            layout.point(data, m, start, span, restricted)


def apply(text, data, record):
    prior = None
    heading = None
    independent = []
    for s, start, span in ctx.excerpts(text):
        if "号機" in s or "エレベータ" in s:
            japanese(s, start, span, data, record)
        if "호기" in s:
            closed = KO_CLOSED.fullmatch(s)
            command = KO_USE.fullmatch(s)
            if closed:
                record(data, closed["id"], access.absolute(start, closed.span("id")))
            if command:
                scope.suggest(data, [(command["id"], access.absolute(start, command.span("id")))])
                if command["when"]:
                    access.guard(data, span, [command["id"]])
        if "直梯" in s or layout.ZH_LIST.search(s):
            directions(s, start, data, record)
        if scope.EN.search(s):
            english(s, start, span, data)
            command = layout.COMMAND_ID.fullmatch(s)
            if command:
                item = (access.key(command[1]), access.absolute(start, command.span(1)))
                if heading and text[heading[1]:start].count("\n") == 1:
                    scope.separate(data, heading[0], [item], [heading[1], span[1]])
                elif not text[:start].strip() or text[:start].rstrip().endswith((".", "!", "。")):
                    independent.append(item)
            down = DEMOLITION.match(s)
            if down and ONGOING.search(s) and not re.search(
                    r"\b(?:cancelled|canceled|postponed|not|if)\b", s, re.I):
                record(data, down["id"], access.absolute(start, down.span("id")))
            if prior and CLOSED.search(s) and text[prior[2]:start].strip() == ".":
                match, offset, _ = prior
                record(data, match["id"], access.absolute(offset, match.span("id")))
        previous = REPLACED.match(s)
        prior = (previous, start, span[1]) if previous else None
        label = s.rstrip(":：")
        role = layout.HEADER.fullmatch(label) or ROLE_HEADING.fullmatch(label)
        heading = (role.lastgroup, span[1]) if role else None
    # A worker or goods instruction elsewhere can suppress a complete
    # standalone passenger direction. Restore only a separately printed use.
    if data.get("purpose_limits"):
        for key, pos in independent:
            if not any(x["span"] == pos for x in data["excluded"]) and not any(
                    x["span"][0] <= pos[0] < x["span"][1] for x in data["purpose_limits"]):
                scope.suggest(data, [(key, pos)])
    data["model"].sort()
    data["condition_spans"].sort()
    for hit in data["affected"]:
        if hit["id"] in data["model"]:
            record(data, hit["id"], hit["span"])
