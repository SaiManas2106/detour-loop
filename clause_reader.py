"""Classify bounded lift groups and align alternatives to their own column.

Preserve literal offsets. Agency, language, digits and source URL are never
sent to the classifier. Do not copy a heading past a paragraph or table break.
"""
from dataclasses import dataclass
import re

import clause_model as model
from passenger_scope import access, separate, suggest, unasserted

# A one-for-one translation preserves indices for combining marks and emoji.
WIDE = str.maketrans({n: n - 0xFEE0 for n in range(0xFF01, 0xFF5F)})
LIFT = r"(?:エレベータ[ー]?|승강기|엘리베이터|升降[機机]|電梯|电梯|直梯|\b(?:elevator|lift)s?\b)"
NOUN = re.compile(LIFT, re.I)
OTHER = re.compile(r"エスカレーター?|에스컬레이터|扶梯|\bescalators?\b", re.I)
UNIT = r"(?:[a-z]{1,4}-?)?\d{1,5}[a-z]?"
JOIN = r"\s*(?:[,、・&·]|及|和|或|및|또는|と|や|\band\b|\bor\b)\s*"
SERIES = rf"{UNIT}(?:{JOIN}{UNIT}){{0,11}}"
TOKEN = re.compile(UNIT, re.I)
SUFFIX = re.compile(rf"(?<![a-z0-9])(?P<ids>{SERIES})\s*(?P<tag>号機|호기|[號号]\s*(?:電梯|电梯|直梯|升降[機机]))", re.I)
PREFIX = re.compile(rf"{LIFT}\s*[:#(]?\s*(?P<ids>{SERIES})(?![a-z0-9]|[ \t]*[-–—~〜/]|[ \t]*[階층号號年月日時])", re.I)
CELL = re.compile(rf"\s*#?(?P<ids>{SERIES})\s*", re.I)
RANGE = re.compile(r"\d\s*(?:[号號]機?|호기)?\s*(?:[-–—~〜/]|\bto\b|から|至|부터)\s*[a-z]*\d", re.I)
RANGE_TAIL = re.compile(r"\s*(?:[至到]|から|부터|[-–—~〜/])\s*[a-z]*\d", re.I)
NEGATED_FAULT = re.compile(r"並未|并未|沒有|没有|未曾|不會|不会|不曾|尚未|未(?=停|暫|暂|關|关)|"
                           r"(?:し|では)ない|ませんでした|하지\s*않|아니[다었며]")
PERIOD = re.compile(r"\b(?:dates?|times?|periods?|windows?|departures?|hours?)\b|運休期間|時間|日付|日期|時[間段]|기간|일자|시간", re.I)
SENTENCE = re.compile(r"[^.!?;\n。！？；]+[.!?;。！？；]?")
# Mentions of availability or terms of use alone are not directions to ride.
INFO = re.compile(r"利用(?:時間|案内|方法|可能|いただい|でき)|利用につい|使用(?:可能|でき)|"
                  r"(?:탑승|이용|사용)\s*(?:가능|시간|안내|방법|제한|규정|재개|중지|중단|정지|불가)|"
                  r"(?:使用|搭乘)(?:時間|时间|需知|規則|规则|須知)|(?:可供|可以)使用|恢复|恢復|"
                  r"(?:別|他)のエレベータ|[他別另]一[台部]|[另其]他|다른\s*(?:승강기|엘리베이터)")
COMMAND = re.compile(r"ご?(?:利用|使用|乗車)(?:を?お願い|して|下さい|ください|願|の上)|"
                     r"お(?:使い|乗り)|乗り換え|(?:이용|사용|탑승)(?:하|해|할|[을를]|\s*(?:후|요망|바랍니다|필요))|"
                     r"(?:[请請]|[须須]|建[议議]|改)(?:改)?(?:搭|乘|用|使用|转|轉)|"
                     r"\b(?:use|take|board|ride)\b", re.I)
GUARD = re.compile(r"期間中|(?<!ご)利用の際|の場合|[卡証證]が必要|カード|작업\s*중|기간\s*(?:중|동안)|"
                   r"持[卡證证]|[輪轮]椅|僅限|仅限|限[於于]|[车車](?:椅子|イス)|\b(?:if|during|while|unless|disabled|wheelchair)\b", re.I)
CARGO_TASK = re.compile(r"運搬|搬[出入]|荷捌|人荷|貨物用|荷物用|화물|물품|자재|하역|반입|搬[運运]|[貨货][運运物梯]|裝卸|装卸")
EXCEPTION = re.compile(r"車椅子|車イス|お客様|휠체어|[輪轮]椅|乗客|旅客|乘客|訪客|访客|passenger|rider", re.I)
MISLEADING = re.compile(r"不建[議议]|不可|不要|並非|勿|[無无]法|禁止|しない|できない|이용하지|금지|"
                        r"申し訳|再開|재개|復旧|恢复|\b(?:unless|if|whether|when|avoid|never|not|no|except)\b", re.I)
CREW = re.compile(r"\b(?:contractors?|builders?|workers?|technicians?|staff|employees?|personnel)\b", re.I)
RESTRICTED = re.compile(r"\b(?:who|if|when|only|provided|without|must)\b", re.I)
PARTIAL = re.compile(r"部分|一部|[單双雙奇偶]數|樓層|楼层|跳[層层]|通過|一時的に|일부|층만|편도|"
                     r"少数|運転休止中の|정지\s*기간|중단\s*기간|期間中の|期間中は")
NON_UNIT = re.compile(r"\s*(?:基|台|階|人|番|度|件|箇所|分|号線|[層层部個]|대|층|명|번|곳|인승|[x×]\d)")
NOT_EQUIPMENT = re.compile(r"\b(?:escalator|floor|exit|date|platform|track|gate|time|capacity)s?\b|"
                           r"エスカレーター?|階数|出入口|승강장|에스컬레이터|출구|樓層|扶梯", re.I)


@dataclass(frozen=True)
class Segment:
    text: str
    start: int

    @property
    def span(self):
        return [self.start, self.start + len(self.text)]


def groups(seg, *, bare=False):
    """Match one governed list. Never interpret a range as its endpoints."""
    if OTHER.search(seg.text):
        return []
    matches = list(SUFFIX.finditer(seg.text)) or list(PREFIX.finditer(seg.text))
    if not matches and bare and (m := CELL.fullmatch(seg.text)):
        matches = [m]
    if len(matches) != 1:
        return []
    hit = matches[0]
    if "tag" in hit.groupdict() and RANGE_TAIL.match(seg.text[hit.end():]):
        return []
    a, b = hit.span("ids")
    if (NON_UNIT.match(seg.text[b:]) or
            any(m.start() < b and m.end() > a for m in RANGE.finditer(seg.text))):
        return []
    if re.search(r"\d\s*[,、・&·]\s*$", seg.text[:a]) or re.match(r"\s*[,、・&·]\s*\d", seg.text[b:]):
        return []
    offset = seg.start + a
    return [(access.key(n[0]), access.absolute(offset, n.span())) for n in TOKEN.finditer(hit["ids"])]


def local_fault(s):
    """Keep punctuation inside an ID list, but never borrow a later subject's outage."""
    hit = SUFFIX.search(s)
    if not hit:
        return False
    left = re.split(r"[,、]", s[:hit.start()])[-1]
    right = re.split(r"[,、]", s[hit.end():], maxsplit=1)[0]
    local = left + hit[0] + right
    return bool(model.PATTERNS["fault"].search(local)) and not NEGATED_FAULT.search(local)


def emit(data, record, pairs, role, span, limited):
    if not pairs:
        return
    if role in ("goods", "staff"):
        positions = [p["span"] for p in data.get(role, [])]
        new = [p for p in pairs if p[1] not in positions]
        if new:
            separate(data, role, new, span)
    elif role == "ride":
        blocked = {tuple(p["span"]) for p in data["excluded"]}
        blocked.update(tuple(p["span"]) for p in data["affected"])
        pairs = [(key, pos) for key, pos in pairs if tuple(pos) not in blocked]
        suggest(data, pairs)
    elif role == "closed":
        unasserted(data, pairs)
        for key, pos in pairs:
            record(data, key, pos)
    if limited and role in ("ride", "goods", "staff") and pairs:
        ids = sorted({key for key, _ in pairs}) if role == "ride" else []
        if not any(set(ids) <= set(q["ids"]) and q["span"][0] <= span[0] and q["span"][1] >= span[1] - 1
                   for q in data.get("qualified", [])):
            access.guard(data, span, ids)


def columns(lines, data, record, choose):
    """Only follow an explicit heading into rows of the same width."""
    heads = None
    limited = False
    for line in lines:
        if "|" not in line.text:
            heads = None
            continue
        cells = []
        cursor = line.start
        for raw in line.text.split("|"):
            cells.append(Segment(raw, cursor))
            cursor += len(raw) + 1
        if any(NOUN.search(c.text) and not re.search(r"\d", c.text) for c in cells):
            heads = []
            for c in cells:
                head = c.text
                keys = model.features(head)
                role = choose(keys)
                if (OTHER.search(head) or not NOUN.search(head) or re.search(r"\d", head)
                        or role == "ride" and not ("substitute" in keys or COMMAND.search(head))):
                    role = "other"
                heads.append((role, bool(NOT_EQUIPMENT.search(head)) or not NOUN.search(head)))
            if all(role == "other" for role, _ in heads):
                heads = None
            limited = any(PERIOD.search(c.text) for c in cells)
            continue
        if not heads or len(cells) != len(heads):
            heads = None
            continue
        for (role, unrelated), cell in zip(heads, cells):
            # A bare number can otherwise be linked to the preceding header
            # by the paragraph reader, even in a time or escalator column.
            if unrelated and not NOUN.search(cell.text):
                a, b = cell.span
                unasserted(data, [(k, pos) for k, pos in data["evidence"].items() if a <= pos[0] < b])
                continue
            if role == "other" or MISLEADING.search(cell.text):
                continue
            keys = model.features(cell.text)
            if set(keys) & {"uncertain", "prohibition", "return", "fault", "crew", "freight", "inventory"}:
                continue
            emit(data, record, groups(cell, bare=True), role, line.span, limited)


def continued(lines, data, record, choose):
    """A heading and an explicit shared action can enclose a short list."""
    for i, line in enumerate(lines):
        if not re.fullmatch(rf"\s*[※*]?\s*{LIFT}(?:は|:)?\s*", line.text, re.I):
            continue
        rows = []
        for seg in lines[i+1:i+8]:
            if not seg.text.strip() or "|" in seg.text or NOUN.search(seg.text):
                break
            if re.fullmatch(r"\s*を?ご?(?:利用|使用)(?:ください|下さい|願います)[。.]?\s*", seg.text):
                for row, pairs in rows:
                    keys = model.features(row.text + " " + seg.text)
                    if choose(keys) == "ride":
                        emit(data, record, pairs, "ride", row.span, bool(GUARD.search(row.text)))
                break
            pairs = groups(seg)
            if not pairs or MISLEADING.search(seg.text):
                break
            rows.append((seg, pairs))


def interpret(seg, context, data, record, choose):
    s = seg.text
    pairs = groups(seg)
    if not pairs or not (NOUN.search(s) or NOUN.search(context)):
        return
    keys = model.features(s)
    role = choose(keys)
    limited = bool(GUARD.search(s))
    if CREW.search(s) and not EXCEPTION.search(s) and RESTRICTED.search(s):
        # A tool-free condition on a work crew is not a general invitation.
        if re.search(r"\b(?:can|may|must|should)\s+(?:use|take|ride|board)\b", s, re.I) and "escort" not in keys:
            # Isolate the audience from a negated description of what they carry.
            audience = re.split(r"\b(?:are not carrying|without|who are not|may|must|can|should)\b", s, maxsplit=1, flags=re.I)[0]
            occupational = choose(model.features(audience))
            if occupational == "staff":
                emit(data, record, pairs, occupational, seg.span, limited)
        return
    if not re.search(r"号機|호기|電梯|电梯|升降[機机]|直梯|엘리베이터|승강기|エレベータ", s):
        return
    if role in ("goods", "staff"):
        if EXCEPTION.search(s) or "escort" in keys or "prohibition" in keys:
            return
        if role == "goods" and not CARGO_TASK.search(s):
            return
        limited = bool(re.search(r"カード|持[卡證证]|출입증", s))
    elif role == "ride":
        if (INFO.search(s) or MISLEADING.search(s) or not COMMAND.search(s)
                or set(keys) & {"crew", "freight", "uncertain"}):
            return
        if not NOUN.search(s) and not re.search(r"号機|호기", s):
            return
        if GUARD.search(context) and not re.search(r"\d", context):
            limited = True
    elif role == "closed":
        if ("return" in keys or "uncertain" in keys or not NOUN.search(s)
                or PARTIAL.search(s) or COMMAND.search(s)
                or not local_fault(s)):
            return
        limited = False
    else:
        return
    emit(data, record, pairs, role, seg.span, limited)


def apply(text, data, record, choose=model.classify):
    plain = text.translate(WIDE)
    if not NOUN.search(plain):
        return
    if "|" not in plain and not CREW.search(plain) and not re.search(r"[ぁ-ヿ一-鿿가-힣]", plain):
        return
    lines, pos = [], 0
    for raw in plain.split("\n"):
        lines.append(Segment(raw, pos))
        pos += len(raw) + 1
    if "|" in plain:
        columns(lines, data, record, choose)
    if "\n" in plain:
        continued(lines, data, record, choose)
    previous = []
    for line in lines:
        if not line.text.strip() or "|" in line.text:
            previous.clear()
            continue
        for match in SENTENCE.finditer(line.text):
            seg = Segment(match[0], line.start + match.start())
            if re.search(r"\d", seg.text):
                interpret(seg, " ".join(previous), data, record, choose)
            previous = [*previous[-1:], seg.text[-120:]]
    data["model"].sort()
    data["condition_spans"].sort()
    for hit in data["affected"]:
        if hit["id"] in data["model"]:
            record(data, hit["id"], hit["span"])
