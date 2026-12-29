"""Bind a status or an instruction to a printed equipment list, never a range."""
import re

UNIT = r"[a-z]{0,3}[0-9]{1,5}[a-z]?"
LABEL = rf"#?[ \t]*{UNIT}"
MANY = re.compile(rf"\b(?:lifts|elevators)[ \t]+(?P<ids>{LABEL}"
                  rf"(?:(?:[ \t]*,[ \t]*(?:and[ \t]+)?|[ \t]+and[ \t]+|[ \t]*&[ \t]*){LABEL}){{1,11}})"
                  r"(?![\w/-])", re.I)
ONE = re.compile(rf"\b(?:lift|elevator)[ \t]+#?[ \t]*(?P<ids>{UNIT})(?![\w/-])", re.I)
NUMBER = re.compile(UNIT, re.I)
EXIT = r"serving exit [a-z0-9]{1,5}(?: \([\w '’-]{1,42}\))?"
STATION = r"at (?:[\w'’-]{1,25} ){1,6}station,?"
STATUS = re.compile(r"(?:(?:is|are|remain|remains|will be) )?(?:temporarily )?"
                    r"(?:unavailable|out of service|closed|inaccessible)\b", re.I)
OTHER = re.compile(r"\b(?:if|unless|when|would|may|might|except|not|no|never|use|take|via|"
                   r"avoid|whether|either|or|near|beside|between|instead of|while|"
                   r"lifts?|elevators?|escalators?)\b", re.I)
CONDITION = re.compile(r"\b(?:if|unless|when|only|except|during|while|or|yesterday|reopened|"
                       r"repaired|restored|returned|now available)\b|[?]", re.I)


def english(text):
    """Match only the grammatical subject immediately followed by its status."""
    for pattern in (MANY, ONE):
        for m in pattern.finditer(text):
            start = max(text.rfind(c, 0, m.start()) for c in ".!?;\n") + 1
            if OTHER.search(text[start:m.start()]):
                continue
            tail = re.split(r"[.!;\n]", text[m.end():m.end()+200], maxsplit=1)[0].strip()
            location = re.match(rf"(?:{EXIT}|{STATION}) +", tail, re.I)
            # Bare singular statuses already have a separate reader.
            if (not location and pattern is ONE) or (location and OTHER.search(location[0])):
                continue
            status = STATUS.match(tail, location.end() if location else 0)
            if not status or CONDITION.search(tail[status.end():]):
                continue
            for hit in NUMBER.finditer(text, *m.span("ids")):
                yield hit[0].upper(), list(hit.span())


# The marker applies to the whole enumeration. Keep leading zeros and offsets.
EQUIPMENT = r"(?:電梯|电梯|升降機|升降机)"
ENUM = r"[0-9]{1,5}(?:[ \t]*、[ \t]*[0-9]{1,5}){1,11}[ \t]*[號号]"
GROUP = re.compile(rf"(?:{EQUIPMENT}[ \t]*(?P<after>{ENUM})|"
                   rf"(?<![A-Za-z0-9、,，~～至\-])(?P<before>{ENUM})[ \t]*{EQUIPMENT})")
STOP = rf"(?:將|将|已|現已|现已)?(?:暫停使用|暂停使用|停止使用|不停靠|暫停服務|暂停服务)(?=[，。；！\n]|$)"
DIRECT = re.compile(rf"(?:{EQUIPMENT})?{STOP}")
WORKS = re.compile(rf"[^，；。！？\n]{{0,64}}(?:更新|施工|維修|维修)[^，；。！？\n]{{0,24}}"
                   rf"，(?:施工|維修|维修)期[間间]{EQUIPMENT}{STOP}")
RESTRICTION = re.compile(r"勿|不得|禁止|請問|请问|是否|不|無法|无法|若|假如|如果|僅限|仅限|"
                         r"限用|專用|专用|員工|员工|貨運|货运|停用|關閉|关闭|維修|维修|暫停|暂停|停駛|停驶|[？?]")
REDIRECT = re.compile(r"(?:改搭|改乘|改用|轉搭|转搭)[「『“]?(?:訪客|访客|乘客)?$")
EXCLUDE = re.compile(r"勿|不得|禁止|不可|切莫|無法|无法|僅限|仅限|專用|专用|員工|员工|貨運|货运")
RANGE = re.compile(r"^(?:至|到|[-–—~～])\s*[0-9０-９]")
INDEX = re.compile(r"[0-9]+")
WIDE = str.maketrans("０１２３４５６７８９", "0123456789")


def normalized(text):
    """Normalize digits only inside complete lift lists. One character in, one out."""
    if not isinstance(text, str) or len(text) > 16000 or "、" not in text:
        return text
    plain = text.translate(WIDE)
    if plain == text:
        return text
    chars = list(text)
    for m in GROUP.finditer(plain):
        chars[m.start():m.end()] = m[0]
    return "".join(chars)


def enumerations(text):
    for m in GROUP.finditer(text):
        left = re.split(r"[。；！\n]", text[:m.start()])[-1]
        right = re.split(r"[。；！\n]", text[m.end():], maxsplit=1)[0].lstrip("」』” ")
        span = m.span("after" if m["after"] else "before")
        members = [(x[0], x.start(), x.end()) for x in INDEX.finditer(text, *span)]
        if len({k for k, _, _ in members}) != len(members):
            continue
        if REDIRECT.search(left):
            if EXCLUDE.search(re.split(r"[，,]", left)[-1] + right) or RANGE.search(right):
                yield "excluded", members
                continue
            valid = (not RESTRICTION.search(left + right)
                     and (not right or re.match(r"[，,或至前抵到通往上下進进出]", right)))
            yield "instruction" if valid else "review", members
        elif not RESTRICTION.search(left):
            works = WORKS.match(right)
            if DIRECT.match(right) or (works and not re.search(
                    rf"{EQUIPMENT}|[號号]|\d+、", works[0].split("，")[0])):
                yield "affected", members


def extend(data, text, record):
    """A positive model decision must point inside the same explicit list."""
    down = list(english(text))
    accepted = {(*data["evidence"][k], k) for k in data["model"]}
    for kind, members in enumerations(text):
        if kind == "affected":
            down.extend((k, [a, b]) for k, a, b in members)
            continue
        anchors = [k for k, a, b in members if (a, b, k) in accepted]
        if not anchors:
            continue
        if kind in ("excluded", "review"):
            data["condition_spans"].append([members[0][1], members[-1][2]])
            if kind == "excluded":
                # Withhold only the local occurrence. Preserve separate conflicts for review.
                for key in anchors:
                    if not any(item["id"] == key for item in data["conflicts"]):
                        data["model"].remove(key)
            continue
        for key, a, b in members:
            if key not in data["model"]:
                data["model"].append(key)
                data["evidence"][key] = [a, b]
                # Do not invent independent classifier scores for additional members.
                data.setdefault("grouped", {})[key] = anchors[0]
        data["model"].sort()
    if data.get("grouped"):
        down.extend((row["id"], row["span"]) for row in data["affected"] if row["id"] in data["grouped"])
    for key, span in down:
        record(data, key, span)


# Do not move a noun across a clause. A local preceding closure is compatible
# with a diversion only when it has its own explicit subject and predicate.
CLOSURE = re.compile(rf"(?:另|第)?([0-9]{{1,5}})[號号]{EQUIPMENT}"
                     rf"(?:[於于](?:活動|活动|施工|維修|维修)(?:期[間间]|時[間间]|时间))?{STOP}")


def noun_last(text):
    """Return original members and a single offset shift for the model view."""
    for m in GROUP.finditer(text):
        if not m["before"]:
            continue
        left = re.split(r"[。；！\n]", text[:m.start()])[-1]
        right = re.split(r"[。；！\n]", text[m.end():], maxsplit=1)[0].lstrip("」』” ")
        earlier, _, immediate = left.rpartition("，")
        previous = CLOSURE.fullmatch(earlier)
        if (not REDIRECT.search(immediate) or RESTRICTION.search(immediate + right)
                or (not previous and RESTRICTION.search(earlier)) or RANGE.search(right)
                or (right and not re.match(r"[，,或至前抵到通往上下進进出]", right))):
            continue
        members = [(x[0], x.start(), x.end()) for x in INDEX.finditer(text, *m.span("before"))]
        if len(set(k for k, _, _ in members)) != len(members):
            continue
        offset = m.start() - len(left)
        prior = (previous[1], [offset + i for i in previous.span(1)]) if previous else None
        yield m, members, prior


def project(text, data, classify, record):
    """Score one equivalent noun-first view, copying back only aligned IDs."""
    if "、" not in text:
        return
    view = list(text)
    groups = []
    for m, members, prior in noun_last(text):
        tail = text[m.end("before"):m.end()]
        noun = tail.lstrip()
        space = tail[:len(tail)-len(noun)]
        view[m.start():m.end()] = noun + space + m["before"]
        groups.append((members, len(tail), prior))
    if not groups:
        return
    transformed = classify("".join(view))
    for members, shift, prior in groups:
        if prior:
            record(data, *prior)
        anchor, start, end = members[0]
        if (anchor not in transformed["model"]
                or transformed["evidence"][anchor] != [start + shift, end + shift]):
            continue
        for key, a, b in members:
            if key in data["model"]:
                continue
            data["model"].append(key)
            data["evidence"][key] = [a, b]
            if key == anchor:
                data.setdefault("projected", {})[key] = transformed["scores"][key]
            else:
                data.setdefault("grouped", {})[key] = anchor
            for existing in list(data["affected"]):
                if existing["id"] == key:
                    record(data, key, existing["span"])
    data["model"].sort()
