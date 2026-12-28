"""Constrain candidate roles before local scoring. Map matches are review leads only."""
from dataclasses import replace
import re
import unicodedata

import context_reader as base

load = base.load
THRESHOLD = base.THRESHOLD
LIFT = r"エレベータ[ー]?"
CIRCLED = r"[①-⑳]"
# Keep a one-to-one mapping from classifier positions to the original notice.
WIDTH = str.maketrans({chr(i): chr(i - 0xfee0) for i in range(0xff10, 0xff1a)})
ATTACHED = re.compile(r"(" + LIFT + r"[ \t]*)(" + CIRCLED + r")(?![①-⑳0-9])")
COUNT = re.compile(r"^\s*(?:基|台|箇所|か所|カ所|人乗|階|階分|番線|番出口|階建|か月|ヶ所|部|座|樓|楼)")
STOP = re.compile(r"使わない|乗らない|使用しない|利用しない|利用にならない|利用なさらない|使用禁止|利用禁止|利用をお控え|"
                  r"ご?利用(?:できま[せず]|できない|になれま[せず]|いただけま[せず])|立入禁止")
REQUEST = re.compile(r"(?:ご?利用|使用|お使い|お乗り|お通り|お回り|お進み|ご乗車)"
                     r"(?:を?お願い|いただき|願い|ください|下さい)|"
                     r"で[^。；、\n]{0,20}(?:へ|まで)(?:お進み|移動|上が|降り)")
SCHEDULE = re.compile(r"(?:停止|休止|中止|休止予定|点検|工事|閉鎖|運休|休業|使用不可)"
                      r"(?:の|する|となる)?(?:期間|日程|時間|場所|対象|予定|日時|箇所|中の設備)")
STATE = re.compile(r"現在(?:ご?利用|使用)(?:可|不可)|運転(?:中|停止)|(?:故障|停止|休止|工事|点検)中|"
                   r"(?:使用|利用)(?:中止|休止|停止|不可)|運転を(?:休止|停止)")
LOCATION = r"(?:北東|北西|南東|南西|北|南|東|西|中央|正面|地下|地上|連絡|自由|駅前)(?:出入口|改札口|改札|通路|入口|出口|口|側)"
MAP = re.compile(r"^[ \t]*(?P<place>" + LOCATION + r")(?:の)?" + LIFT +
                 r"[ \t]*(?P<code>[①-⑳]|[A-Z]{0,2}\d{1,4}[A-Z]?)(?:号機)?[ \t]*$", re.M)
WORD = re.compile(LIFT)
ALTERNATIVE = re.compile(r"ほかの|他の|別の|最寄り|代替|側|付近|近隣|出口|入口|改札|通路|方面|"
                         + LOCATION + r"|階の|口の|隣の|向かい|設置|経由|前の|そば|隣接")
# A completed repair can coexist with a past instruction in one publication.
RESTORED = re.compile(r"復旧(?:済|し|しま|いた|のお知らせ|[）)])|修繕が完了|運転を再開し|利用を再開し")


def normalize(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 16000:
        raise ValueError("Provide one nonempty notice up to 16,000 characters.")
    if not WORD.search(text):
        return text
    # A circled number may have two digits but occupies one position. Use a
    # digit for tokenization only. Restore its exact value before scoring.
    return ATTACHED.sub(lambda m: m[1]+"0", text.translate(WIDTH))


def mentions(original, value):
    for m in base.contextualize(value):
        if original != value:
            codes = tuple((unicodedata.normalize("NFKC", original[a:b])
                           if re.fullmatch(CIRCLED, original[a:b]) else key, a, b)
                          for key,a,b in m.codes)
            m = replace(m, codes=codes)
        yield m


def contextualize(text):
    return mentions(text, normalize(text))


def role(text, mention, labels):
    """Use only the candidate's clause. An instruction later in the notice can repeat an ID."""
    if mention.style != "native":
        return ""
    _, a, b = mention.codes[0]
    if a in labels:
        return "map"
    if COUNT.match(text[b:b+10]) and text[a:b].isdecimal():
        return "quantity"
    if not WORD.search(text[max(0,a-20):b+15]):
        return ""
    if STOP.search(mention.right):
        return "warning"
    if REQUEST.search(mention.right):
        return ""
    prior_line = text[max(0,a-220):a].split("\n")[-2:-1]
    if STATE.search(mention.right) or SCHEDULE.search(mention.left) or (
            prior_line and SCHEDULE.search(prior_line[0]) and not REQUEST.search(mention.left)):
        return "status"
    return ""


def directions(text, coded):
    """Capture a location only when the text tells readers to use a lift there."""
    for sentence in re.finditer(r"[^。\n！？；]+", text):
        s = sentence[0]
        if not WORD.search(s) or not ALTERNATIVE.search(s):
            continue
        last = list(WORD.finditer(s))[-1]
        after = s[last.end():]
        if not REQUEST.search(after) or STOP.search(after):
            continue
        if any(sentence.start() <= a < sentence.end() for a in coded):
            continue
        yield [sentence.start(), sentence.end()]


def predict(text, weights, *, decide=role, extract=mentions):
    value = normalize(text)
    labels = list(MAP.finditer(text))
    label_offsets = {m.start("code") for m in labels}
    ignored, coded = [], set()

    def candidates(source):
        for m in extract(text, source):
            kind = decide(source, m, label_offsets)
            if not kind:
                coded.update(a for _,a,_ in m.codes)
                yield m
                continue
            for key, a, b in m.codes:
                ignored.append(dict(id=key, span=[a,b], reason=kind))

    data = base.predict(value, weights, extract=candidates)
    data["excluded"] = ignored
    data["warnings"].extend(dict(id=r["id"], span=r["span"]) for r in ignored if r["reason"] == "warning")
    descriptions = list(directions(text, coded))
    data["description_spans"] = sorted(data["description_spans"] + descriptions)
    leads = []
    for m in labels:
        place = m["place"]
        for a,b in descriptions:
            # Avoid a shared suffix such as north gate inside northeast gate.
            if re.search(r"(?<![東西南北])" + place + r"(?:の)?" + LIFT, text[a:b]):
                leads.append(dict(id=unicodedata.normalize("NFKC",m["code"]), location=place,
                                  span=list(m.span("code")), direction_span=[a,b]))
                break
    data["map_leads"] = leads
    data["update_spans"] = [list(m.span()) for m in RESTORED.finditer(text)]
    return data
