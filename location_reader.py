"""Keep station directions separate from equipment identifiers."""
import re
import unicodedata

import evidence_reader as base

load = base.load
contextualize = base.contextualize
THRESHOLD = base.THRESHOLD
SIDE = r"(?:北東|北西|南東|南西|北|南|東|西|中央)"
SIDE_CODE = re.compile(r"(?P<key>" + SIDE + r"[0-9０-９]{1,3})(?=エレベータ)")
# A numbered exit names a place. Keep all alternatives in an explicit list.
JP_EXIT = re.compile(r"((?:[0-9０-９]+番?(?:か|と|・|、|及び|または|又は|もしくは))*"
                     r"[0-9０-９]+番?)(?:出入り口|出入口|出口|入口)")
EN_EXIT = re.compile(r"\b(?:exits?|entrances?)\s+((?:\d+[A-Za-z]?\s*"
                     r"(?:,\s*(?:(?:and|or)\s+)?|/|(?:and|or)\s+))*\d+[A-Za-z]?)(?!\w)", re.I)
KEY = re.compile(r"\d+[A-Za-z]?")
PLACE = re.compile(base.LOCATION + r"|[一-龯ぁ-んァ-ン]{1,9}駅の|付近|地下街|一方の|片方の|"
                   r"ほかの|他の|別の|向かい|近隣|最寄り|反対側|いずれかの|隣の|" + SIDE_CODE.pattern)
ACTION = re.compile(r"(?:ご利用|お使い|使用)(?:を(?:。|$)|[）)]?を?ご検討|[）)]?ください|下さい|"
                    r"を?お願い|いただき|願い)|お回りください")
VETO = re.compile(r"使用不可|利用不可|利用でき|利用いただけま[せず]|ご遠慮|禁止|閉鎖|休止|使用停止|"
                  r"ご利用いただくため|使用でき|運転停止|工事対象|お控え|使えま[せず]")
EN_VETO = re.compile(r"\b(?:not|avoid|never|instead of|except|closed|unavailable|cannot|don['’]t)\b",re.I)


def decide(text, mention, labels):
    reason = base.role(text, mention, labels)
    if reason:
        return reason
    _,a,b = mention.codes[0]
    if (mention.style == "native" and a and text.startswith("エレベータ",b)
            and text[a:b].isdecimal() and re.search(SIDE+r"$",text[max(0,a-2):a])):
        return "location"
    return ""


def additional(text, existing, ids):
    for sentence in re.finditer(r"[^。\n！？；]+",text):
        a,b = sentence.span()
        if any(c < b and a < d for c,d in existing) or any(a <= i < b for i in ids):
            continue
        s = sentence[0]
        if not PLACE.search(s) or base.STOP.search(s):
            continue
        lifts = list(base.WORD.finditer(s))
        if not lifts or VETO.search(s[lifts[-1].end():]):
            continue
        if ACTION.search(s[lifts[-1].end():]):
            yield [a,b]


def places(text, spans):
    """Report source-backed exit keys. A digit alone cannot identify the lift."""
    found = []
    for a,b in spans:
        line = text[a:b]
        if EN_VETO.search(line):
            continue
        for match in SIDE_CODE.finditer(line):
            found.append(dict(kind="side",key=unicodedata.normalize("NFKC",match["key"]),
                              span=[a+match.start(),a+match.end()]))
        for pattern in (JP_EXIT,EN_EXIT):
            for m in pattern.finditer(line):
                for code in KEY.finditer(line, *m.span(1)):
                    found.append(dict(kind="exit",key=unicodedata.normalize("NFKC",code[0]).upper(),
                                      span=[a+code.start(),a+code.end()]))
    return found


def predict(text, weights):
    data = base.predict(text, weights, decide=decide)
    current = data["description_spans"]
    ids = {span[0] for span in data["evidence"].values()}
    data["description_spans"] = sorted(current+list(additional(text, current, ids)))
    data["places"] = places(text, data["description_spans"])
    return data


def compare_exits(reference, draft):
    """Compare only stated lift access points. Never decide on a route."""
    def exits(row):
        return sorted({x["key"] for x in row["places"] if x["kind"] == "exit"})
    source, copy = exits(reference), exits(draft)
    if not source or reference["update_spans"] or draft["update_spans"]:
        return dict(status="manual",source=source,draft=copy,missing=[],extra=[])
    missing = sorted(set(source)-set(copy))
    extra = sorted(set(copy)-set(source))
    return dict(status="check" if missing or extra else "same", source=source,
                draft=copy,missing=missing,extra=extra)
