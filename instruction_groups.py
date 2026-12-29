"""Read bounded equipment lists as a group, before assigning a role to any member."""
import re

import passenger_context as ctx
import passenger_scope as scope
from passenger_scope import access

# Match on one-to-one folded text. Never expand ranges or infer a missing prefix.
NUM = r"[0-9]{1,5}"
WORKER = re.compile(r"(?:職員|従業員|駅員|作業員|役員|関係者|スタッフ|業者)専?用")
JP = re.compile(rf"(?P<kind>{ctx.JP_FREIGHT.pattern}|{WORKER.pattern})?"
                rf"エレベーター?\s*[（(]?\s*(?P<ids>{NUM}(?:\s*(?:号機\s*)?(?:[・、,]|及び)\s*{NUM}){{0,7}})"
                rf"\s*号機\s*[）)]?")
REQUEST = re.compile(r"\s*(?:にて|で|を)\s*ご?(?:利用|使用)(?:ください|下さい|願|お願い)")
DEST = re.compile(r"(?:\d+\s*(?:[Ff階]|階部分)|地上階|地下階)(?:へ|に)(?:は|行|向)")
CN = re.compile(r"(?:请|請)(?:改|轉|转)?(?:搭乘|乘坐|使用|搭|用)\s*[（(]?\s*"
                r"(?P<ids>[A-Za-z]{0,4}\d{1,5}(?:\s*[号號])?"
                r"(?:\s*[、,，或和及與与]\s*[A-Za-z]{0,4}\d{1,5}(?:\s*[号號])?){0,7})"
                r"\s*[）)]?\s*(?:電梯|电梯|升降機|升降机)")
CN_APPROACH = re.compile(r"(?:由|從|从|經|经).{1,32}(?:到達|到达|抵達|抵达|進入|进入|前來|前来)"
                         r"(?:的|之)?(?:旅客|乘客|訪客|访客|觀眾|观众|遊客|游客|人員|人员|客人)\s*[,，]\s*$")
KR_IDS = rf"{NUM}(?:\s*(?:호기\s*)?(?:,|，|·|및|또는|혹은|와|과)\s*{NUM}){{0,7}}\s*호기"
KR_NOUN = r"(?:엘리베이터|승강기)"
KR = re.compile(rf"(?:(?<![0-9.,~～－–—/-])(?P<before>{KR_IDS})\s*{KR_NOUN}|"
                rf"{KR_NOUN}\s*[(（]?\s*(?P<after>{KR_IDS})\s*[)）]?)"
                r"\s*(?:를|을)?\s*(?:이용|사용)\s*"
                r"(?:필요|하시면\s*됩니다|하세요|해\s*주(?:세요|십시오)|하시기\s*바랍니다|하십시오|바랍니다)"
                r"(?=$|\s|[,，])")
VETO = re.compile(r"もし|仮に|以外|除く|ではなく|不要|限りません|お断り|ご遠慮|"
                  r"만약|금지|폐쇄|불가|점검|고장|공사|않|마세요|대신|말고|아닌|아닙|경우|없이|"
                  r"請勿|请勿|勿用|禁止|维修|維修|故障|關閉|关闭|以外")
RESTRICTED = re.compile(r"직원용|관리자용|화물용|貨梯|货梯|貨物用|货物用|貨運|货运")
SEPARATOR = re.compile(r"\d\s*(?:호기|[號号]機?)?\s*[-–—~～/至到]\s*$")


def members(hit, start, group):
    return [(access.key(n[0]), access.absolute(start, n.span()))
            for n in access.TOKEN.finditer(hit.string, *hit.span(group))]


def exclude(data, kind, pairs, span):
    known = {tuple(p["span"]) for p in data.get(kind, [])}
    if not all(tuple(pos) in known for _, pos in pairs):
        scope.separate(data, kind, pairs, span)


def japanese(s, start, span, data):
    if scope.NEGATIVE.search(s) or VETO.search(s) or scope.INTERVAL.search(s):
        return
    matches = list(JP.finditer(s))
    for m in matches:
        pairs = members(m, start, "ids")
        command = REQUEST.match(s[m.end():])
        # Do not let a load-in preamble attach to a second passenger instruction.
        if (len(matches) == 1 and not ctx.RIDERS.search(s) and
                (m["kind"] or (command and ctx.LOADING.search(s[:m.start()])))):
            kind = "staff" if WORKER.fullmatch(m["kind"] or "") else "goods"
            exclude(data, kind, pairs, span)
        elif command and DEST.search(s[:m.start()]):
            ids = [k for k, p in pairs if k in data["model"] and data["evidence"][k] == p]
            if ids:
                access.guard(data, span, ids)


def grouped(s, start, span, data):
    # A comma may introduce a new instruction or separate IDs. Complete the
    # list first. A condition, range or negative context cannot license new IDs.
    for rule in (KR, CN):
        for m in rule.finditer(s):
            group = ("before" if m["before"] else "after") if rule == KR else "ids"
            pairs = members(m, start, group)
            before = s[:m.start()]
            left = re.split("[,，]", before)[-1]
            right = re.split("[,，]", s[m.end():])[0]
            local = left + m[0] + right
            if (SEPARATOR.search(before) or re.search(r"\d\s*[,，]\s*$", before)
                    or scope.INTERVAL.search(local) or VETO.search(local)
                    or scope.NEGATIVE.search(local) or ctx.CN_VETO.search(local)
                    or ctx.CN_VETO.search(before) or re.search(r"만약|경우|假設|假设", before)
                    or re.match(r"\s*(?:[~～–—-]|(?:至|到)\s*\d+\s*[号號])", right)):
                continue
            if scope.PRIVATE.search(local) or scope.FREIGHT.search(local) or RESTRICTED.search(local):
                if not ctx.RIDERS.search(local):
                    staff = scope.PRIVATE.search(local) or re.search(r"직원용|관리자용", local)
                    exclude(data, "staff" if staff else "goods", pairs,
                            [start + m.start() - len(left), start + m.end() + len(right)])
                continue
            if rule == CN:
                tail = s[m.end():]
                if re.fullmatch(r"\s*[,，]?\s*(?:僅限|仅限|限)(?:員工|员工|職員|职员|工作人員|工作人员)(?:搭乘|使用)?", tail):
                    exclude(data, "staff", pairs, [start + m.start(), span[1]])
                    continue
                if not re.search("[號号]", m[group]) or ctx.RESTRICTION.search(s):
                    continue
            scope.suggest(data, pairs)
            if rule == CN and CN_APPROACH.search(before):
                access.guard(data, span, sorted(k for k, _ in pairs))


# A complete named building can be a destination for an alternative without
# being an asset number. Stop at the noun, before any subsequent walking leg.
BUILDING = re.compile(
    r"\b(?:(?i:use|take|go to|proceed to|you can find|there is)\s+(?:(?i:the|an?|another)\s+)?"
    r"(?:(?i:alternative|alternate|other|accessible|passenger)\s+)?(?i:lift|elevator))"
    r"\s+(?i:inside|outside|in|by|at|near|beside|next to)\s+(?:(?i:the)\s+)?"
    r"(?P<place>(?:[A-Z][\w'’-]{1,28}\s+){1,6}(?i:building|terminal|hall|centre|center|pavilion|annex))\b")
DIRECTION = re.compile(r"\b(?:if|when|while)\s+(?:you\s+are\s+)?(?:arriving|departing|travelling|"
                       r"traveling|heading|leaving|entering|coming|going|approaching|boarding)\b", re.I)
GERMAN = re.compile(r"\bAufzug\s+(?:Nr\s+)?(?P<id>[a-z]{0,4}\d{1,5}[a-z]?)"
                    r"\s*[:–-]?\s*(?:ist\s+)?(?:derzeit\s+)?außer Betrieb$", re.I)
CAVEAT = re.compile(r"\b(?:wenn|falls|sofern|nicht|kein|nie|nur|war|wäre|ob|noch|wieder|"
                     r"vielleicht|gestern|zuvor|außer|sollte|könnte|möglicherweise)\b", re.I)


def apply(text, data, record):
    for s, start, span in ctx.excerpts(text):
        if "エレベータ" in s:
            japanese(s, start, span, data)
        if scope.EAST.search(s):
            grouped(s, start, span, data)
        if scope.EN.search(s) and not (scope.NO_ACTION.search(s) or scope.STAFF.search(s)
                or scope.LOAD.search(s) or access.DANGER.search(s) or scope.PREMISE.search(s)):
            for m in BUILDING.finditer(s):
                if re.match(r"\s*[-–/]\s*\w", s[m.end():]):
                    continue
                pos = access.absolute(start, m.span("place"))
                if any(p["place"] == pos for p in data.get("access_points", [])):
                    continue
                limited = bool(DIRECTION.search(s) or access.CUE.search(s) or access.AUDIENCE.search(s))
                if limited:
                    access.guard(data, span, [])
                points = data.setdefault("access_points", [])
                points[:] = [p for p in points if p["place"][1] <= pos[0] or p["place"][0] >= pos[1]]
                points.append(dict(place=pos, span=span, restriction=limited,
                                   key=" ".join(m["place"].casefold().split())))
        status = GERMAN.search(s)
        if status and not CAVEAT.search(s[:status.start()]):
            record(data, access.key(status["id"]), access.absolute(start, status.span("id")))
    data["model"].sort()
    data["condition_spans"].sort()
    for hit in data["affected"]:
        if hit["id"] in data["model"]:
            record(data, hit["id"], hit["span"])
