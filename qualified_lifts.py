"""Bind lift instructions to explicit qualifications and their own status clauses."""
import re

from lift_lists import UNIT, WIDE

# Keep offsets when a label contains a period. A new sentence, bullet or
# question starts a new context. Ranges, floor and platform labels are not IDs.
ABBR = re.compile(r"\bNos?\.(?=\s*#?[a-z]{0,3}\d)", re.I)
SENTENCE = re.compile(r"[^.!?;\n。！？；]+[.!?;\n。！？；]?")
LABEL = rf"(?:(?:nos?|numbers?)\s+)?#?\s*{UNIT}(?![\w./–—-])"
NOUN = r"(?:elevator|lift)"
SUBJECT = re.compile(rf"\b{NOUN}s?\s+(?P<ids>{LABEL}(?:(?:\s*(?:&|,)\s*(?:and\s+)?|\s+and\s+)"
                     rf"(?:{NOUN}\s+)?{LABEL}){{0,9}})", re.I)
NUMBER = re.compile(UNIT, re.I)
STATE = r"(?:is|are|remains?|will be|will remain)\s+(?:(?:still|temporarily|currently)\s+)?"
DOWN = re.compile(rf"\s+{STATE}(?:off[ -]?line|not available|unavailable|out of (?:service|order)|"
                  r"not in service|closed|shut down)\b", re.I)
BOTH = re.compile(rf"[^,;]{{0,86}},\s*(?:both|these two)\s+{NOUN}s(?=\s)", re.I)
AVAILABLE = re.compile(rf"\s+{STATE}available\s+(?:with service to|for|serving|to)\s+"
                       r"(?:floors?|levels?)\s+[-–\d]", re.I)
IMPOSSIBLE = re.compile(r"\b(?:if|unless|when|whenever|once|until|whether|either|or|might|would|may|"
                        r"not|never|avoid|use|take|via|instead of|except|between|near|beside|"
                        r"freight|goods|staff|only|escalators?|lifts?|elevators?)\b|[/–—-]\s*$", re.I)
LIMIT = re.compile(r"\b(?:only\s+)?(?:if|unless|whenever|when|provided that|in case|in the event)\b", re.I)
REVERSE = re.compile(r"\b(?:no longer|reopened|repaired|restored|returned|back in service|"
                     r"now available|yesterday|not true|incorrect|cancelled|canceled|except)\b", re.I)
ACTION = re.compile(rf"\b(?:use|take|ride|using|taking)\s+(?:the\s+)?(?:passenger\s+)?{NOUN}s?\s+"
                    rf"(?P<ids>{LABEL}(?:\s+or\s+(?:{NOUN}\s+)?{LABEL})?)", re.I)
CUE = re.compile(r"\b(?:if|unless|when|whenever|while|provided that|in case|in the event|"
                 r"only (?:during|after|before|with|for|between)|for [^,;]{2,50} only)\b", re.I)
RESTRICTED = re.compile(r"\b(?:only (?:staff|employees|personnel)|(?:staff|employees|personnel) only)\b", re.I)
DIRECT = re.compile(r"(?:^|[,:\u2014]\s*|\b(?:you|riders|customers|passengers)\s+"
                    r"(?:may|can|should|must)\s+|\b(?:stairs|unavailable|closed|offline|out of service)\s+)"
                    r"(?:then\s+)?(?:please\s+)?(?:only\s+)?$", re.I)
BLOCK = re.compile(r"\b(?:never|avoid|cannot|mustn['’]t|don['’]t|do not|should not|must not|may not|"
                   r"can't|can’t|do not have to|instead of|not to|would|could|fire|emergency)\b", re.I)
UNSAFE_END = re.compile(r"^\s*(?:[–—/~-]|\d|or\b|and\s+(?:#?\d|lift|elevator)|,\s*(?:#?\d|and\s+#?\d)|"
                        r"to\s+#?\d|through\s+#?\d|is\b|are\b)", re.I)
ALIAS = re.compile(rf"^\s*\(\s*({UNIT})\s*\)", re.I)
PREMISE = re.compile(r"\b(?:if|when|unless|while)\s+(?:(?:you|passengers|riders|customers)\s+"
                     r"(?:(?:can|do|must|typically|often)\s+)?)?$", re.I)

# The repeated noun must explicitly refer back to exactly two units.
ZH = r"(?:電梯|电梯|升降機|升降机)"
PAIR = re.compile(rf"(?<![\d.、,~～至到\-])(\d{{1,5}})\s*[號号]\s*(?:及|和|與|与|、)\s*"
                  rf"(\d{{1,5}})\s*[號号]\s*{ZH}")
PAIR_STATUS = re.compile(r"(?:(?:將|将|已|現已|现已)?(?:暫停使用|暂停使用|停止使用|停用|暫停服務|暂停服务))"
                         r"(?=[，,、：:。；！\n]|$)")
BACKREF = re.compile(rf"[^，,]{{0,40}}[，,]\s*(?:該|该|此|這|这)?[兩两二2][部台座]{ZH}")
VETO = re.compile(r"若|如有|假如|如果|將會否|是否|可能|或|不|未|勿|暫緩|延期|取消|恢復|恢复|"
                  r"貨|货|消防|僅限|仅限|員工|员工|專用|专用|[?？]")


def codes(match, offset):
    return [(n[0].upper(), [offset + n.start(), offset + n.end()])
            for n in NUMBER.finditer(match.string, *match.span("ids"))]


def relax(data, ids):
    """Withdraw only the unqualified interpretation of that exact occurrence."""
    omit = {tuple(span) for _, span in ids}
    data["affected"] = [h for h in data["affected"] if tuple(h["span"]) not in omit]
    for conflict in data["conflicts"]:
        conflict["affected_spans"] = [s for s in conflict["affected_spans"] if tuple(s) not in omit]
    data["conflicts"] = [c for c in data["conflicts"] if c["affected_spans"]]


def statuses(sentence, offset, data, record):
    for subject in SUBJECT.finditer(sentence):
        intro = sentence[:subject.start()]
        if IMPOSSIBLE.search(intro):
            continue
        ids = codes(subject, offset)
        if len(set(key for key, _ in ids)) != len(ids):
            continue
        end = subject.end()
        pair = BOTH.match(sentence, end)
        if pair:
            bridge = pair[0].split(",")[0]
            if len(ids) != 2 or re.search(r"\b(?:lifts?|elevators?|escalators?|if|or|and|not)\b|#?\d", bridge, re.I):
                continue
            end = pair.end()
        outage = DOWN.match(sentence, end)
        if outage:
            tail = re.split(r",\s*(?=(?:please |then )?(?:use|take|ride)\b)", sentence[outage.end():],
                            maxsplit=1, flags=re.I)[0]
            if LIMIT.match(tail.lstrip(" ,")) or re.search(r"\b(?:only|except)\b", tail, re.I):
                relax(data, ids)
                data.setdefault("status_limits", []).append([offset, offset + len(sentence)])
            elif not LIMIT.search(tail) and not REVERSE.search(sentence):
                for key, span in ids:
                    record(data, key, span)
        elif (len(ids) == 1 and not pair and AVAILABLE.match(sentence, end)
              and not LIMIT.search(sentence) and not REVERSE.search(sentence)):
            key, span = ids[0]
            data.setdefault("availability", []).append(
                dict(id=key, span=span, context=[offset, offset + len(sentence)]))


def unasserted(data, ids):
    """Keep unrelated instructions and the underlying candidate scores intact."""
    for key, span in ids:
        if key in data["model"] and data["evidence"][key] == span:
            data["model"].remove(key)
            data["conflicts"] = [c for c in data["conflicts"] if c["id"] != key]


def instructions(sentence, offset, data):
    protected = RESTRICTED.search(sentence)
    if not (CUE.search(sentence) or protected or sentence.endswith("?")):
        return
    for hit in ACTION.finditer(sentence):
        left, right = sentence[:hit.start()], sentence[hit.end():]
        ids = codes(hit, offset)
        alias = ALIAS.match(right)
        if alias and len(ids) == 1 and alias[1].upper() in data["model"]:
            key = alias[1].upper()
            ids = [(key, data["evidence"][key])]
        if protected or sentence.endswith("?"):
            unasserted(data, ids)
            data.setdefault("status_limits", []).append([offset, offset + len(sentence)])
            continue
        if PREMISE.search(left) or re.match(r"^\s*(?:[–—/~-]|(?:to|through)\s+#?)\s*\d", right, re.I):
            unasserted(data, ids)
            continue
        already = any(k in data["model"] and data["evidence"][k] == span for k, span in ids)
        # A negative in the premise can be the reason to use the lift.
        command = re.split(r"[,:\u2014]|\b(?:stairs|unavailable|closed|offline)\s+", left, flags=re.I)[-1]
        strong = (not alias and DIRECT.search(left) and not UNSAFE_END.match(right)
                  and not re.match(r"(?:using|taking)\b", hit[0], re.I)
                  and not BLOCK.search(command) and not re.search(
                      r"\b(?:fire|emergency|do not use|never use|freight only|staff only)\b", sentence, re.I))
        if not (already or strong):
            continue
        if strong:
            for key, span in ids:
                if key not in data["model"]:
                    data["model"].append(key)
                    data["evidence"][key] = span
        span = [offset, offset + len(sentence)]
        if span not in data["condition_spans"]:
            data["condition_spans"].append(span)
        data.setdefault("qualified", []).append(
            dict(ids=[k for k, _ in ids if k in data["model"]], span=span))


def pair_status(sentence, offset, data, record):
    if VETO.search(sentence):
        return
    matches = list(PAIR.finditer(sentence))
    if len(matches) != 1:
        return
    hit = matches[0]
    if hit[1] == hit[2] or re.search(rf"{ZH}|\d+\s*[號号]|至\s*$", sentence[:hit.start()]):
        return
    end = hit.end()
    repeat = BACKREF.match(sentence, end)
    if repeat:
        if re.search(rf"{ZH}|\d+\s*[號号]", repeat[0].split("，")[0].split(",")[0]):
            return
        end = repeat.end()
    if PAIR_STATUS.match(sentence, end):
        for i in (1, 2):
            record(data, hit[i], [offset + pos for pos in hit.span(i)])


def apply(text, data, record):
    if not re.search(r"lift|elevator|電梯|电梯|升降", text, re.I):
        return
    value = ABBR.sub(lambda m: m[0][:-1] + " ", text.translate(WIDE))
    for part in SENTENCE.finditer(value):
        s = part[0].strip()
        if not s:
            continue
        offset = part.start() + len(part[0]) - len(part[0].lstrip())
        # Keep decimal and range fragments out of the equipment parser.
        if s.endswith(".") and value[part.end():part.end()+1].isdigit():
            continue
        if re.search(r"\b(?:lifts?|elevators?)\b", s, re.I):
            if not s.endswith(("?", "？")):
                statuses(s, offset, data, record)
            instructions(s.rstrip(".!"), offset, data)
        if "號" in s or "号" in s:
            pair_status(s, offset, data, record)
    if data.get("qualified"):
        data["model"].sort()
        data["condition_spans"].sort()
        for hit in list(data["affected"]):
            if hit["id"] in data["model"]:
                record(data, hit["id"], hit["span"])
