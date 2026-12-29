"""Resolve intended users at the level of a clause and keep original source offsets."""
import re

import access_evidence as access
from qualified_lifts import ABBR, BLOCK, PREMISE, SENTENCE, WIDE, unasserted

# Split only on a new action or audience. A comma after "for freight" or
# between items in a list must keep that phrase with the instruction.
BOUNDARY = re.compile(
    r"(?:,\s*(?:(?:but|while|and)\s+)?|\s+(?:but|while|and)\s+)"
    r"(?=(?:passengers?|riders?|customers?|visitors?|staff|employees?|personnel)\s+(?:may|can|must|should|use|take)\b"
    r"|(?:please\s+)?(?:use|take|ride)\s+(?:the\s+)?(?:lift|elevator)\b"
    r"|(?:lift|elevator)\s+#?[\w-]+\s+for\s+(?:passengers|visitors|customers|staff|deliveries|goods)\b)", re.I)
OBJECT = (r"(?:(?:the|medical|hazardous|clinical|infectious|liquid|solid|construction|laboratory|"
          r"recyclable|bulk|heavy|hospital|contaminated|commercial|industrial)\s+){0,4}"
          r"(?:waste|rubbish|garbage|trash|refuse|materials?|supplies|equipment|freight|goods|cargo|"
          r"deliveries|parcels?|furniture|merchandise|laundry|trolleys|carts?)\b")
LOAD = re.compile(
    r"\b(?:for\s+(?:(?:the\s+)?(?:transport(?:ation)?|movement|delivery|removal|disposal)\s+of\s+|"
    r"(?:carrying|transporting|moving|delivering|removing)\s+)?|to\s+(?:carry|transport|move|deliver|remove)\s+)"
    + OBJECT + r"|\b(?:freight|goods|deliveries|cargo|waste|loading)\s*[- ]only\b", re.I)
WORKERS = r"(?:(?:authori[sz]ed|hospital|maintenance|station|service|security)\s+)?(?:staff|employees|personnel|contractors|workers)"
STAFF = re.compile(rf"\b(?:only\s+{WORKERS}|{WORKERS}(?:\s+use)?[- ]only|"
                   rf"(?:reserved for|restricted to|for use by|for the exclusive use of)\s+{WORKERS}|"
                   rf"{WORKERS}\s+(?:(?:may|must|should|can|are to)\s+)?(?:only\s+)?(?:take|use|ride)"
                   rf"(?=\s+(?:the\s+)?(?:staff\s+)?(?:lift|elevator)s?\b)|"
                   rf"{WORKERS}:\s*(?:please\s+)?(?:take|use|ride)|(?:for|by)\s+{WORKERS}\s*$)\b", re.I)
PUBLIC = re.compile(r"\b(?:passengers?|customers?|visitors?|riders?|travell?ers?)\s+"
                    r"(?:(?:should|may|can|must|are advised to)\s+)?(?:also\s+)?(?:please\s+)?(?:use|take|ride)\b", re.I)
SHARED = re.compile(r"\b(?:and|or)\s+(?:passengers?|customers?|visitors?|riders?|the public)\b", re.I)
ELIDED = re.compile(r"\s+for\s+(?:passengers|visitors|customers|riders)\b", re.I)
ASSIST = re.compile(r"\b(?:with\s+(?:a(?:n)?\s+)?(?:staff|employee|attendant)(?:\s+(?:assistance|escort|member|support))?"
                    r"|(?:escorted|accompanied|assisted)\s+by\s+(?:a\s+)?staff"
                    r"|(?:registration|check[- ]?in|sign[- ]?in)\b[^,;]{0,40}\b(?:mandatory|required|necessary)"
                    r"|(?:must|need to)\s+(?:check in|register|sign in)"
                    r"|(?:disabled|mobility[- ]impaired|wheelchair) (?:passengers|travell?ers|users|customers))\b", re.I)
EN = re.compile(r"\b(?:lifts?|elevators?)\b", re.I)
ACTION = re.compile(r"\b(?:use|take|ride)\s+(?:the\s+)?(?:(?:other|freight|passenger|service|accessible)\s+)?$", re.I)
NO_ACTION = re.compile(r"\b(?:not|never|avoid|cannot|instead of|may not|don['’]t)\b", re.I)
OR_ID = re.compile(rf"\s+or\s+(?:(?:lift|elevator)\s+)?(?P<ids>{access.LABEL})", re.I)

# Landmarks can precede a platform. Keep a trailing platform label with its
# direction. Do not follow a second movement verb into a walking destination.
PLATFORM = rf"(?:platforms?|tracks?|gates?|exits?)\s+{access.TAGS}"
ROAD = r"(?:[a-z][\w'’-]{0,26}\s+){1,4}(?:street|road|avenue|lane|boulevard|square|way|st|rd|ave)"
PLACE = re.compile(
    rf"\s+(?:"
    rf"(?P<landmark>(?:behind|beyond|past|inside|outside|next to|beside)\s+(?:the\s+)?"
    rf"(?:(?:ticket|fare|station|main|exit|entry)\s+)?(?:gates?|barriers?|turnstiles?|ticket office|ticket machines?)"
    rf"(?:\s+{access.TAGS})?"
    rf"(?:\s+(?:at|on|for|by|near|to)\s+{PLATFORM})?)"
    rf"|(?:on|at|by|near|beside|in|via)\s+(?:the\s+)?(?P<side>(?:{access.SIDE}\s+{PLATFORM}"
    rf"|{ROAD}\s+(?:side|entrance|exit|gate|concourse))))\b", re.I)


def separate(data, kind, pairs, span):
    """Apply a restriction to these occurrences, preserving other evidence of the same ID."""
    entries = data.setdefault(kind, [])
    for code, pos in pairs:
        item = dict(id=code, span=pos)
        if item not in entries:
            entries.append(item)
        if not any(r["span"] == pos for r in data["excluded"]):
            data["excluded"].append(dict(**item, reason=kind))
    unasserted(data, pairs)
    data.setdefault("purpose_limits", []).append(dict(kind=kind, span=span, ids=[k for k, _ in pairs]))
    a, b = span
    def keep(s):
        return not (a <= s[0] and s[1] <= b)
    for name in ("description_spans", "condition_spans", "status_limits"):
        if name in data:
            data[name] = [s for s in data[name] if keep(s)]
    for name, field in (("places", "span"), ("access_points", "place"), ("qualified", "span"),
                        ("instruction_mentions", "span"), ("track_leads", "span")):
        if name in data:
            data[name] = [h for h in data[name] if keep(h[field])]


def suggest(data, pairs):
    for code, pos in pairs:
        if code not in data["model"]:
            data["model"].append(code)
            data["evidence"][code] = pos


def units(s, start):
    for hit in access.GROUP.finditer(s):
        def read(group):
            return [(access.key(n[0]), access.absolute(start, n.span()))
                    for n in access.TOKEN.finditer(s, *group.span("ids"))]
        end = hit.end()
        pairs = read(hit)
        more = OR_ID.match(s, end)
        if more:
            pairs.extend(read(more))
            end = more.end()
        yield hit.start(), end, pairs


def location(data, s, start, span, restricted):
    for command in access.COMMAND.finditer(s):
        left = s[:command.start()]
        if (BLOCK.search(left) or PREMISE.search(left) or NO_ACTION.search(left)
                or access.DANGER.search(re.split(r"[,:\u2014]", left)[-1])):
            continue
        point = PLACE.match(s, command.end())
        if not point or access.DANGER.search(s[point.end():]):
            continue
        name = point.lastgroup
        a, b = pos = access.absolute(start, point.span(name))
        if re.match(r"\s*[/–—-]\s*\w", s[point.end():]):
            continue
        if any(start <= p["place"][0] <= a and p["place"][1] >= b for p in data.get("access_points", [])):
            continue
        if restricted:
            access.guard(data, span, [])
        # Replace a partial match, e.g. "opposite platform" without its number.
        entries = data.setdefault("access_points", [])
        entries[:] = [p for p in entries if p["place"][1] <= a or p["place"][0] >= b]
        entries.append(dict(place=pos, span=span, restriction=restricted,
                            key=" ".join(point[name].casefold().split())))


def english(data, s, start, mixed, other):
    if not EN.search(s):
        return
    span = [start, start + len(s)]
    groups = list(units(s, start))
    pairs = {tuple(pos): k for _, _, members in groups for k, pos in members}
    pairs = [(k, list(pos)) for pos, k in pairs.items()]
    load = LOAD.search(s)
    if load and re.match(r"\s+(?:lifts?|elevators?|service)\b", s[load.end():], re.I):
        load = None  # The purpose of a journey differs from an asset description.
    kind = "goods" if load else "staff" if STAFF.search(s) else None
    if SHARED.search(s):
        kind = None
    if not pairs and not access.COMMAND.search(s) and not re.search(r"\butili[sz]e\b", s, re.I):
        kind = None
    if kind and not NO_ACTION.search(s):
        separate(data, kind, pairs, span)
        return
    assist = bool(ASSIST.search(s))
    restricted = assist or bool(access.CUE.search(s) or access.AUDIENCE.search(s))
    location(data, s, start, span, restricted)
    if assist:
        for point in data.get("access_points", []):
            if start <= point["place"][0] < span[1]:
                point["restriction"] = True
                access.guard(data, span, [])
    for a, b, pairs in groups:
        left, right = s[:a], s[b:]
        if mixed and not left.strip() and ELIDED.match(right) and not access.DANGER.search(right):
            suggest(data, pairs)
            continue
        if (not ACTION.search(left) or NO_ACTION.search(left) or access.DANGER.search(right)
                or access.RANGE.match(right) or re.match(r"\s*(?:is|are|will|was|were)\b", right, re.I)):
            continue
        action = ACTION.search(left)
        if PREMISE.search(left[:action.start()]) or BLOCK.search(left):
            continue
        direct = PUBLIC.search(left) or access.DIRECT.search(left[:action.start()])
        if direct:
            other.extend(pairs)
            if assist or mixed and PUBLIC.search(left):
                suggest(data, pairs)
        ids = [k for k, p in pairs if k in data["model"] and data["evidence"][k] == p]
        if assist and ids:
            access.guard(data, span, ids)


EAST = re.compile(r"エレベータ|엘리베이터|승강기|電梯|电梯|升降機|升降机")
NUMBER = r"(?<![\d.~/～－–—-])\d{1,5}(?!\d)"
ASSET = re.compile(rf"({NUMBER})\s*(?:号機|號機|호기|[號号]\s*(?:電梯|电梯|升降機|升降机))")
PRIVATE = re.compile(r"(?:(?:職員|職工|員工|员工|作業員|従業員|関係者|スタッフ|業者)専?用|"
                     r"(?:員工|员工|職員|职员|工作人員|工作人员)[專专]用|"
                     r"(?:직원|관계자|관리자|임직원|근무자)\s*전용)")
FREIGHT = re.compile(r"荷物専用|貨物専用|搬入専用|載貨專用|货物专用|물품\s*전용|화물\s*전용")
NEGATIVE = re.compile(r"禁止|しない|できません|出来ません|利用不可|使用不可|停止|休止|点検|使用中止|"
                      r"이용하지|이용\s*불가|금지|중지|사용하지|운행\s*중단|고장|"
                      r"禁止|请勿|請勿|不得|暂停|暫停|不可使用|不能使用|停用")
INTERVAL = re.compile(r"\d\s*(?:[号號]機|호기)?\s*(?:[~～–—/-]|から|至|부터)\s*\d")
JAPANESE = re.compile(
    rf"(?P<ids>{NUMBER}\s*号機(?:\s*(?:または|又は|もしくは|及び|と|、)\s*\d{{1,5}}\s*号機)?)"
    r"(?:\s*[（(][^0-9（）()。、]{1,14}[）)])?\s*(?:の\s*エレベーター?)?\s*[）)]?\s*"
    r"(?:を|にて)\s*ご?(?:利用|使用)\s*(?:ください|下さい|願います|お願いいたします)")
KOREAN = re.compile(
    rf"(?:엘리베이터|승강기)\s*(?:이용\s*시\s*)?[(（]?\s*"
    rf"(?P<ids>{NUMBER}\s*호기(?:\s*(?:또는|혹은|및|와|과|,|·)\s*\d{{1,5}}\s*호기){{0,5}})"
    r"[)）]?\s*(?:를|을)?\s*(?:이용|사용)(?:하세요|해\s*(?:주|이동|주시)|하시기|하여|해요|바랍니다|하십시오)")
CHINESE = re.compile(rf"(?:請|请)(?:改|轉|转)?(?:搭乘|乘坐|使用|搭|用)\s*(?:第\s*)?"
                     rf"(?P<ids>{NUMBER}\s*[號号]\s*(?:電梯|电梯|升降機|升降机))")


def multilingual(data, s, offset):
    if not EAST.search(s):
        return
    for clause in re.finditer(r"[^，,]+", s):
        value = clause[0]
        start = offset + clause.start()
        if not EAST.search(value):
            continue
        span = [start, start + len(value)]
        def ids(a, b):
            return [(t[1], access.absolute(start, t.span(1))) for t in ASSET.finditer(value, a, b)]
        if INTERVAL.search(value):
            continue
        if PRIVATE.search(value) or FREIGHT.search(value):
            separate(data, "staff" if PRIVATE.search(value) else "goods", ids(0, len(value)), span)
            continue
        if NEGATIVE.search(value):
            if re.search(r"禁止|しないで|이용하지|사용하지|请勿|請勿|不得", value):
                unasserted(data, ids(0, len(value)))
            continue
        for rule in (JAPANESE, KOREAN, CHINESE):
            for hit in rule.finditer(value):
                if rule == JAPANESE and "エレベータ" not in hit[0] and not re.search(
                        r"エレベーター?\s*[（(]?\s*$", value[:hit.start()]):
                    continue
                suggest(data, ids(*hit.span("ids")))


def apply(text, data, record, *, boundary=BOUNDARY):
    plain = ABBR.sub(lambda m: m[0][:-1] + " ", text.translate(WIDE).replace("\u00a0", " "))
    other = []
    for part in SENTENCE.finditer(plain):
        sentence = part[0].strip()
        if not sentence or sentence.endswith(("?", "？")):
            continue
        if sentence.endswith(".") and plain[part.end():part.end()+1].isdigit():
            continue
        s = sentence.rstrip(".!;。！；")
        offset = part.start() + len(part[0]) - len(part[0].lstrip())
        split = [m for m in boundary.finditer(s) if EN.search(s, 0, m.start())]
        for a, b in zip([0] + [m.end() for m in split], [m.start() for m in split] + [len(s)]):
            english(data, s[a:b], offset + a, bool(split), other)
        if split and not re.search(r"\b(?:closed|offline|unavailable|out of service|down)\b", s, re.I):
            if any(offset <= item["span"][0] < offset + len(s) for item in data.get("purpose_limits", [])):
                data["status_limits"] = [s0 for s0 in data.get("status_limits", []) if s0 != [offset, offset + len(s)]]
        multilingual(data, s, offset)
    excluded = {k for h in data.get("purpose_limits", []) for k in h["ids"]}
    suggest(data, [(k, p) for k, p in other if k in excluded])
    for row in data["conflicts"]:
        row["recommendation_span"] = data["evidence"][row["id"]]
    data["model"].sort()
    data["condition_spans"].sort()
    for hit in data["affected"]:
        if hit["id"] in data["model"]:
            record(data, hit["id"], hit["span"])
