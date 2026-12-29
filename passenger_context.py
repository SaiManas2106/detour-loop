"""Read the immediate purpose, time and status of a numbered lift in its own clause."""
import re

import passenger_scope as scope
from lift_lists import RESTRICTION
from passenger_scope import access, ABBR, SENTENCE, WIDE

# A reported instruction can switch speakers in the middle of a sentence.
# Keep inventories ahead of "indicating that" outside the restricted assertion.
PERSON = r"(?:visitors?|passengers?|customers?|riders?|travell?ers?|guests?)"
REPORTED = (rf"{PERSON}\s+(?:(?:are|were|is|was)\s+(?:supposed|asked|directed|instructed|advised|required)"
            rf"\s+to|must|should|may|can)\s+(?:please\s+)?(?:use|take|ride)\s+(?:the\s+)?")
BOUNDARY = re.compile(scope.BOUNDARY.pattern + rf"|(?:,\s*(?:(?:while|but|and)\s+)?|\s+(?:while|but|and)\s+)"
                      rf"(?={REPORTED})|\s+(?:indicating|stating|showing|announcing)\s+that\s+", re.I)
NEW_AUDIENCE = re.compile(rf"^{REPORTED}$", re.I)
INVENTORY = re.compile(r"\b(?:had|has|have|contains|includes|are)\s+(?:\d+|two|three|four|five|several)\s+"
                       r"(?:lifts|elevators)\s*[(：:]\s*([^);.]{1,85})", re.I)
TIME = r"\d{1,2}(?::[0-5]\d)?\s*(?:am|pm|h)?"
PERIOD = re.compile(rf"\b(?:between\s+{TIME}\s+and\s+{TIME}|from\s+{TIME}\s+(?:until|to)\s+{TIME}|"
                    r"during\s+(?:the\s+|a\s+)?(?:(?:planned|scheduled|temporary|power|maintenance|electrical|"
                    r"service|construction|overnight|repair)\s+){0,3}(?:work|works|outage|shutdown|repairs|closure))\b", re.I)
SUBJECT = re.compile(rf"\b(?:elevators?|lifts?)\s+(?P<ids>{access.LABEL}(?:\s*(?:and|&|,)\s*{access.LABEL}){{0,6}})"
                     r"\s+(?:is|are|will be|remain|remains)\s+(?:temporarily\s+)?"
                     r"(?:unavailable|out of service|closed|offline)\b", re.I)
CONTEXT = re.compile(r"\b(?:if|unless|except|not|might|may|cancelled|canceled|restored|reopened|"
                     r"between lifts|between elevators|no longer|previously|yesterday)\b", re.I)
CN_UNIT = r"[号號]\s*(?:電梯|电梯|升降機|升降机)"
CN_USE = re.compile(rf"(?:请|請)(?:改|轉|转)?(?:搭乘|乘坐|使用|搭|用)\s*(?:第\s*)?"
                    rf"(?P<ids>\d{{1,5}}(?:\s*(?:、|和|或|及|與|与)\s*\d{{1,5}}){{1,8}})\s*{CN_UNIT}")
CN_DOWN = re.compile(rf"(?<![\dA-Za-z.至到、～~–—-])(?P<id>\d{{1,5}})\s*{CN_UNIT}\s*(?:將|将|已|現已|现已)?"
                     r"(?:暫停|暂停|停止)(?:對外|对外)?(?:服務|服务|使用)(?=$|[，,：:。！；\s])")
CN_VETO = re.compile(r"若|如有|假如|如果|可能|是否|或將|或将|不|未|恢復|恢复|取消|延期|僅限|仅限|除外|請勿|请勿|禁止")
CN_RANGE = re.compile(rf"(\d{{1,5}})\s*(?:[号號]\s*)?[~～至到–—-]\s*(\d{{1,5}})\s*{CN_UNIT}")
KR_USE = re.compile(r"(?<![\d.~/～－–—-])(\d{1,5})\s*호기\s*(?:(?:경사형|수직형|장애인용|일반)\s*)?"
                    r"(?:엘리베이터|승강기)(?:를|을)?\s*(?:이용|사용)"
                    r"(?:$|하세요|해\s*주|하시기|하십시오|하여|해\s*이동)")
JP_TIME = re.compile(r"(?:時|時間|営業|開館|閉館|開店|閉店).{0,26}(?:前|以降|以前|まで|の間).{0,26}(?:場合|際|方|は)")
JP_FREIGHT = re.compile(r"荷物用|貨物用|搬入用|荷捌き用")
LOADING = re.compile(r"搬入|搬出|運搬|積み下ろし|荷下ろし|荷卸し")
RIDERS = re.compile(r"車いす|車椅子|お客様|利用者|乗客|来場者|ご来場|来館者")


def excerpts(text):
    plain = ABBR.sub(lambda m: m[0][:-1] + " ", text.translate(WIDE).replace("\u00a0", " "))
    for m in SENTENCE.finditer(plain):
        sentence = m[0].strip()
        if not sentence or sentence.endswith(("?", "？")):
            continue
        if sentence.endswith(".") and plain[m.end():m.end()+1].isdigit():
            continue
        start = m.start() + len(m[0]) - len(m[0].lstrip())
        sentence = sentence.rstrip(".!;。！；")
        if sentence:
            yield sentence, start, [start, start + len(sentence)]


def suggested_here(data, span):
    return [k for k in data["model"] if span[0] <= data["evidence"][k][0] < span[1]]


def english(s, start, span, data, record):
    for inv in INVENTORY.finditer(s):
        if not re.search(r"\b(?:use|take|ride|go|via)\b", inv[1], re.I):
            ids = suggested_here(data, access.absolute(start, inv.span(1)))
            scope.unasserted(data, [(k, data["evidence"][k]) for k in ids])
    for boundary in BOUNDARY.finditer(s):
        clause = s[boundary.end():]
        for a, b, pairs in scope.units(clause, start + boundary.end()):
            if (NEW_AUDIENCE.fullmatch(clause[:a]) and not scope.STAFF.search(clause)
                    and not scope.LOAD.search(clause) and not scope.NO_ACTION.search(clause)
                    and not access.DANGER.search(clause[b:]) and not access.RANGE.match(clause[b:])):
                scope.suggest(data, pairs)
                # The default audience is the travelling public. A dedicated
                # visitor or guest instruction has a narrower audience.
                if re.match(r"(?:visitors?|guests?)\b", clause, re.I):
                    access.guard(data, [start + boundary.end(), span[1]], sorted(k for k, _ in pairs))
            break
    if not PERIOD.search(s) or CONTEXT.search(s):
        return
    for hit in SUBJECT.finditer(s):
        if re.search(r"\b(?:if|use|take|or|near)\b", s[:hit.start()], re.I):
            continue
        tokens = list(access.TOKEN.finditer(s, *hit.span("ids")))
        if len(tokens) == 1 and re.match(r"(?:lifts|elevators)\b", hit[0], re.I):
            continue
        for token in tokens:
            record(data, access.key(token[0]), access.absolute(start, token.span()))
        # Never turn the stated interval into an unqualified real-time state.
        if span not in data.get("status_limits", []):
            data.setdefault("status_limits", []).append(span)
        if span not in data["condition_spans"]:
            data["condition_spans"].append(span)
    ids = suggested_here(data, span)
    if ids:
        access.guard(data, span, ids)


def asian(s, start, span, data, record):
    if JP_TIME.search(s):
        # A repeated ID may have its highest-scoring occurrence later on.
        ids = sorted({m[1] for m in scope.ASSET.finditer(s) if m[1] in data["model"]})
        if not re.search(r"ご?(?:使用|利用)(?:くださ|下さ|願|お願い)", s):
            ids = []
        if ids:
            access.guard(data, span, ids)
    if JP_FREIGHT.search(s) and LOADING.search(s) and not RIDERS.search(s) and not scope.NEGATIVE.search(s):
        # A load-in request and an equipment noun are both required.
        for m in re.finditer(r"(?:荷物用|貨物用|搬入用|荷捌き用)エレベーター?\s*[（(]?\s*(\d{1,5})\s*号機", s):
            scope.separate(data, "goods", [(m[1], access.absolute(start, m.span(1)))], span)
    for clause in re.finditer(r"[^，,]+", s):
        value = clause[0]
        offset = start + clause.start()
        for interval in CN_RANGE.finditer(value):
            scope.unasserted(data, [(interval[n], access.absolute(offset, interval.span(n))) for n in (1, 2)])
        if scope.INTERVAL.search(value) or scope.PRIVATE.search(value) or scope.FREIGHT.search(value):
            continue
        if not CN_VETO.search(value):
            for m in CN_DOWN.finditer(value):
                record(data, m["id"], access.absolute(offset, m.span("id")))
            if not RESTRICTION.search(s) and not scope.NEGATIVE.search(value):
                for m in CN_USE.finditer(value):
                    if not re.match(r"\s*(?:至|到|[~～–—-])\s*\d", value[m.end():]):
                        scope.suggest(data, [(n[0], access.absolute(offset + m.start("ids"), n.span()))
                                             for n in re.finditer(r"\d+", m["ids"])])
        if not scope.NEGATIVE.search(value) and not re.search(r"화물용|직원용|공사|금지|점검|불가능", value):
            for m in KR_USE.finditer(value):
                scope.suggest(data, [(m[1], access.absolute(offset, m.span(1)))])


def apply(text, data, record):
    scope.apply(text, data, record, boundary=BOUNDARY)
    for s, start, span in excerpts(text):
        if scope.EN.search(s):
            english(s, start, span, data, record)
        if scope.EAST.search(s):
            asian(s, start, span, data, record)
            if re.search(r"(?:如果|若|如有).{0,80}[，,].{0,12}(?:請|请)(?:改|轉|转)?(?:搭|乘|用|使用)", s):
                ids = suggested_here(data, span)
                if ids:
                    access.guard(data, span, ids)
    data["model"].sort()
    data["condition_spans"].sort()
    for hit in data["affected"]:
        if hit["id"] in data["model"]:
            record(data, hit["id"], hit["span"])
