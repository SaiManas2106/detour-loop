"""Resolve short directions under a shared heading without reusing stale permissions."""
import re

import audience_role
import clause_reader as cr
from passenger_scope import LOAD, access, separate, unasserted

# A heading can govern a line and subsequent transfers. Discard its scope
# at a blank line, table, a new audience, or a line unrelated to lifts.
RIDE = re.compile(r"\b(?:take|board|ride|use|transfer to|change to)\b|乗り換え|乗車|乗って|ご利用|"
                  r"ご使用|搭乘|改乘|改搭|乘坐|[轉转]乘|탑승|승차|갈아타|이용", re.I)
TRANSFER = re.compile(r"\b(?:then|transfer|change to|next)\b|乗り換|次に|再[轉转]|[轉转]乘|"
                      r"갈아타|이후|환승|다음|→", re.I)
CARGO = re.compile(r"搬[出入]|[荷貨]物専用|[貨货][運运物]|반입|화물|荷捌|자재|물품|"
                   r"\b(?:loading|cargo|goods|freight|deliveries|shipping)\b", re.I)
PUBLIC = re.compile(r"乗客|旅客|お客|来場|乘客|訪客|访客|승객|방문객|passengers?|visitors?|riders?|customers?|guests?", re.I)
ASSIST = re.compile(r"付き添い|同伴|동행|도움|陪同|協助|协助|\b(?:escorted|accompanied|escort|assistance)\b", re.I)
LOADING_TITLE = re.compile(r"^(?:[^\w]*\d*[.、)]?\s*)?(?:장비|물품|화물|자재)\s*(?:반입|반출)(?:구|방법|안내)?\s*:?$")
LOADING_NOTE = re.compile(r"(?:카트|끌차|대차|운반용|하역|handcart|trolley|台車)", re.I)
FLOOR_LIMIT = re.compile(r"(?:이용|운행)\s*(?:중지|정지|제한)\s*\([^)]{1,35}층\)")
KOREAN_INFO = re.compile(r"탑승\s*(?:시\s*)?(?:주의|안전|방법|수칙|금지|규정|교육)|탑승객|이용객")
PARTS = re.compile(r"(?<=[。！？；;])|,\s*(?=(?:승객|직원|화물|방문객|물품)[은는이가])|"
                   r"(?<=\.)\s+(?=(?:then |next |transfer |(?:take|use) (?:lift|elevator)|"
                   r"(?:passengers?|staff|workers?|visitors?)\b))", re.I)
STOP = re.compile(r"(?<![a-z])(?:not|avoid|never|unless|hypothetical|might|instead of|except|example)\b|"
                  r"不可|勿|不[要可得]|禁止|未開|できません|しない|ないで|금지|하지|불가|폐쇄|않|마세요|"
                  r"[?？]|エスカレーター|에스컬레이터|扶梯", re.I)
LIMIT = re.compile(r"(?:with|requires?) (?:an? )?(?:pass|key|escort|card)\b|"
                   r"신분증|출입증|소지자만|동행|주차\s*(?:[시후]|한 경우)|(?:이용|운영)\s*(?:가능\s*)?시간|"
                   r"専用カード|カードが必要|付き添い|[专專]用[电電]梯|持卡|陪同|僅限|仅限", re.I)
KO_NOUN = r"(?:엘리베이터|승강기)"
KO_GROUP = re.compile(rf"(?<![a-z0-9])(?P<ids>{cr.UNIT}(?:\s*(?:호기)?\s*(?:[,·・、]|및|또는)\s*{cr.UNIT}){{0,11}}"
                      rf"|(?:\d{{1,3}}\.){{2,8}}\d{{1,3}})\s*호기", re.I)
KO_FRONT = re.compile(KO_NOUN + r"\s*[:(]?\s*$")
KO_BACK = re.compile(r"\s*" + KO_NOUN)
KO_ACTION = re.compile(r"\s*(?:" + KO_NOUN + r")?\s*\)?\s*(?:[을를에만]\s*)?"
                       r"(?:탑승|승차|갈아타|이용)(?!\s*(?:가능|시간|안내|방법|수칙|금지|제한|중지))")
KO_DEST = re.compile(r"에서.{0,45}(?:오십시|오세|오시|이동|가세|가십시)")
KO_RANGE = re.compile(r"(?:[‐–—~〜/-]|\d\.|부터)\s*$")
ZH_LIST = re.compile(rf"(?P<ids>{cr.UNIT}\s*[号號](?:\s*(?:或|和|及|、)\s*{cr.UNIT}\s*[号號]){{1,10}})"
                     r"\s*(?:[电電]梯|升降[機机])", re.I)
START = re.compile(r"^\s*(?:(?:from|starting at|leave|exit)\s+)?(?:lift|elevator)\s+#?(" + cr.UNIT + r")\b"
                   r"(?:(?!\b(?:take|ride|use|closed|offline|unavailable|out of service)\b).){0,110}?"
                   r"\b(?:to reach|to get to|walk to|continue to|head to)\s+(?:lift|elevator)\s+#?("
                   + cr.UNIT + r")\b", re.I)
ORIGIN_ZH = re.compile(r"(?:從|从|由)(" + cr.UNIT + r")[号號](?:升降[機机]|[电電]梯)\s*(?:改搭|改乘|[轉转]乘)"
                       r"(" + cr.UNIT + r")[号號]", re.I)
TITLE = re.compile(r"[號号](?:[電电]梯|升降[機机]).{0,14}(?:施工|維修|维修|更新).{0,6}(?:公告|通知)\s*$")
SUSPENDED = re.compile(r"(?:[電电]梯|升降[機机])(?:將|将)?(?:予|被)?(?:停用|暫停使用|暂停使用)")
CONTINGENCY = re.compile(r"(?:\bif\b|in the event|when|whenever).{0,140}\b(?:lifts?|elevators?)\b"
                         r".{0,110}\b(?:unavailable|closed|out of service|offline)\b.{0,140}\b(?:shuttle|taxi|bus)\b", re.I)
SPECIAL_SERVICE = re.compile(r"(?:ascensore|ascensori).{0,250}(?:taxi|navetta).{0,90}"
                             r"(?:esclusivamente|soltanto|solo |limitato)", re.I | re.S)
LANDMARK = re.compile(
    r"\b(?:alternative|alternate|another) (?:accessible )?(?:lift|elevator) is available "
    r"(?:in|at|inside|near) (?:the )?((?:[a-z][\w'-]* ){1,4}"
    r"(?:shops|mall|arcade|lobby|entrance|building|concourse|hall|plaza|wing|passage))"
    r"(?=[.,;]|$| (?:which|that|where|to)\b)", re.I)


def pairs(match, offset):
    return [(access.key(n[0]), access.absolute(offset, n.span()))
            for n in cr.TOKEN.finditer(match.string, *match.span("ids"))]


def header(s):
    if not s or len(s) > 76 or re.search(r"\d|[|]", s):
        return None
    if not (s.endswith(":") or CARGO.search(s) and
            (s.endswith(("か。", "か?", "方法", "入口", "手順")) or len(s) < 14)):
        return None
    if re.search(r"\b(?:not|except|no|without)\b|禁止|不可|以外|제외", s, re.I):
        return None
    if CARGO.search(s) and not PUBLIC.search(s):
        return "goods"
    if ASSIST.search(s):
        return "escort"
    if "crew" in cr.model.features(s) and not PUBLIC.search(s):
        return "staff"
    if PUBLIC.search(s):
        return "public"
    return None


def ko_groups(s, start):
    for hit in KO_GROUP.finditer(s):
        left, right = s[:hit.start()], s[hit.end():]
        if KO_RANGE.search(left) or re.match(r"\s*(?:[-‐–—~〜/]|부터|에서\s*\d+\s*호기)", right):
            continue
        if not (KO_FRONT.search(left) or KO_BACK.match(right)):
            continue
        if not (KO_ACTION.match(right) or KO_DEST.search(right[:110])):
            continue
        if re.search(r"(?:차량|주차타워|계단|검사|공사|보수|수리|교체|승차장|호선)\s*$", left):
            continue
        yield from pairs(hit, start)


def in_scope(s, start, heading):
    """Match only lift phrases, never arbitrary numbers in directions."""
    items = list(ko_groups(s, start))
    if re.search(r"[请請](?:搭|改|使|乘)|[轉转]乘|改搭|改乘", s):
        for hit in ZH_LIST.finditer(s):
            if not re.search(r"[-‐–—~〜/至到]\s*$", s[:hit.start()]) and not cr.RANGE_TAIL.match(s[hit.end():]):
                items.extend(pairs(hit, start))
    if heading and RIDE.search(s):
        if heading in ("goods", "staff") and cr.NOUN.search(s) and not cr.RANGE.search(s):
            # Two explicit numbered lifts can be separated by a description of their locations.
            matches = list(cr.SUFFIX.finditer(s))
            if len(matches) > 1:
                return [p for h in matches for p in pairs(h, start)]
        if not items:
            items.extend(cr.groups(cr.Segment(s, start)))
    return items


def title_fault(lines, data, record):
    for line, detail in zip(lines, lines[1:]):
        if not TITLE.search(line.text) or not SUSPENDED.search(detail.text):
            continue
        if (len(cr.NOUN.findall(detail.text)) != 1 or cr.SUFFIX.search(detail.text)
                or re.search(r"未|不|其他|另|若|可能|恢[復复]|[?]|[|]", detail.text + line.text)):
            continue
        hits = cr.groups(line)
        if len(hits) == 1:
            cr.emit(data, record, hits, "closed", line.span, False)


def start_point(line, data):
    hit = START.search(line.text) or ORIGIN_ZH.search(line.text)
    if not hit or STOP.search(line.text) or cr.CREW.search(line.text) or CARGO.search(line.text):
        return
    origin, target = [(access.key(hit[i]), access.absolute(line.start, hit.span(i))) for i in (1, 2)]
    if origin[0] == target[0]:
        return
    unasserted(data, [origin])
    if not any(r["span"] == origin[1] for r in data["excluded"]):
        data["excluded"].append(dict(id=origin[0], span=origin[1], reason="origin"))
    if re.search(r"\bfor\s+(?:levels?|floors?|[A-Z])", line.text[hit.end():]):
        access.guard(data, line.span, [target[0]])


def named_alternative(line, data):
    if STOP.search(line.text) or CARGO.search(line.text) or cr.CREW.search(line.text):
        return
    for m in LANDMARK.finditer(line.text):
        if re.search(r"\b(?:if|unless|whether|when|only|no|example)\b", line.text[:m.start()], re.I):
            continue
        point = access.absolute(line.start, m.span(1))
        existing = data.setdefault("access_points", [])
        if not any(row["place"][0] < point[1] and row["place"][1] > point[0] for row in existing):
            existing.append(dict(place=point, span=line.span, restriction=False, key=m[1].casefold()))


def segments(raw, pos):
    """Keep offsets through indentation, sentence breaks and inline headings."""
    cursor = 0
    for boundary in PARTS.finditer(raw):
        yield from split_heading(raw[cursor:boundary.start()], pos + cursor)
        cursor = boundary.end()
    yield from split_heading(raw[cursor:], pos + cursor)


def split_heading(s, pos):
    if not s.strip():
        return
    start = pos + len(s) - len(s.lstrip())
    part = s.strip()
    key, colon, rest = part.partition(":")
    if rest.strip() and header(key + colon):
        yield cr.Segment(key + colon, start)
        yield cr.Segment(rest.strip(), start + len(part) - len(rest.lstrip()))
    else:
        yield cr.Segment(part, start)


def apply(text, data, record, choose=audience_role.select):
    plain = text.translate(cr.WIDE)
    if not (cr.NOUN.search(plain) or re.search(r"ascensor[ei]\b|호기", plain, re.I)):
        return
    lines, pos = [], 0
    for raw in plain.split("\n"):
        line = cr.Segment(raw.strip(), pos + len(raw) - len(raw.lstrip()))
        if "|" in raw and "호기" in raw and FLOOR_LIMIT.search(raw) and re.search(r"운행\s*구간|이용\s*가능", raw):
            access.guard(data, line.span, [])
        if "|" in raw or not line.text:
            lines.append(line)
        else:
            lines.extend(segments(raw, pos))
        pos += len(raw) + 1
        if CONTINGENCY.search(line.text):
            access.guard(data, line.span, [])
    service = SPECIAL_SERVICE.search(plain)
    if service:
        access.guard(data, list(service.span()), [])
    title_fault(lines, data, record)
    heading, anchor, section, note = None, 0, False, False
    for line in lines:
        s = line.text
        if not s or "|" in s:
            heading = None
            continue
        start_point(line, data)
        named_alternative(line, data)
        label = "goods" if LOADING_TITLE.fullmatch(s) else header(s)
        if label:
            heading, anchor, section, note = label, line.start, True, False
            continue
        if heading == "goods" and section and not note and LOADING_NOTE.search(s) and cr.INFO.search(s):
            note = True
            continue
        if heading and not section and not TRANSFER.search(s):
            heading = None
        implied = heading and TRANSFER.search(s) and re.search(r"号機|호기", s)
        if not (cr.NOUN.search(s) or implied):
            heading = None
            continue
        if STOP.search(s) or KOREAN_INFO.search(s):
            # A prohibition inside a staff-only section does not release its next step.
            if not (section and heading in ("staff", "goods")):
                heading = None
            continue
        keys = set(cr.model.features(s))
        if keys.intersection({"fault", "return", "prohibition", "uncertain"}):
            heading = None
            continue
        if PUBLIC.search(s) and heading in ("staff", "goods"):
            heading = None
        # Freight offices can be destinations. Require a task for English prose.
        task = LOAD.search(s) if re.search(r"\b(?:lifts?|elevators?)\b", s, re.I) else CARGO.search(s)
        if task and not PUBLIC.search(s) and RIDE.search(s) and not ASSIST.search(s):
            heading, anchor, section = "goods", line.start, False
        for hit in ZH_LIST.finditer(s):
            if cr.RANGE_TAIL.match(s[hit.end():]):
                unasserted(data, pairs(hit, line.start))
        items = in_scope(s, line.start, heading)
        limits = LIMIT.search(s)
        if not items:
            if limits and re.search(r"[专專]用[电電]梯", s):
                selected = [k for k in data["model"] if line.start <= data["evidence"][k][0] < line.span[1]]
                if selected:
                    access.guard(data, line.span, selected)
            heading = None
            continue
        if heading == "goods":
            keys.add("freight")
        if heading in ("staff", "escort"):
            keys.add("crew")
        if heading == "escort":
            keys.add("escort")
        keys.add("action")
        role = choose(tuple(sorted(keys)))
        if role in ("goods", "staff"):
            fresh = [p for p in items if not any(r["span"] == p[1] for r in data.get(role, []))]
            if fresh:
                separate(data, role, fresh, line.span)
            if not heading:
                heading, anchor, section = role, line.start, False
        elif role == "ride" and (not cr.INFO.search(s) or KO_DEST.search(s)):
            limited = bool(limits or heading == "escort" or ASSIST.search(s))
            span = [anchor, line.span[1]] if heading == "escort" else line.span
            cr.emit(data, record, items, role, span, limited)
        if heading == "escort":
            section = False
    data["model"].sort()
    data["condition_spans"].sort()
    for hit in data["affected"]:
        if hit["id"] in data["model"]:
            record(data, hit["id"], hit["span"])
