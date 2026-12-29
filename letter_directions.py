"""Bind single letters to actual lift instructions, keeping the original offsets."""
import re
import unicodedata

from outage_mentions import Mention

# A map caption on its own does not tell anyone to take the lift.
JP_LIFT = r"エレベータ(?:ー)?"
LETTER = r"[A-ZＡ-Ｚ]"
PREFIX = rf"(?<![A-Za-zＡ-Ｚａ-ｚ0-9０-９])(?P<key>{LETTER})[ \t]*{JP_LIFT}"
PLACE_LABEL = re.compile(r"(?:出入口|出口|入口|改札口?|ゲート|ホーム|のりば|乗り場|通路|階段|区画|棟)[ \t]*$")
JAPANESE = re.compile(
    rf"(?:{PREFIX}|{JP_LIFT}[ \t]*[〖【（(「][ \t]*(?:(?:図|記号)[：:][ \t]*)?"
    rf"{JP_LIFT}[ \t]*(?P<caption>{LETTER})[ \t]*[〗】）)」])"
    r"[ \t]*(?:を(?:ご利用|お使い|使用)(?:ください|下さい|願います)|"
    r"で[^。！？\n]{0,20}(?:下り|降り|上がっ|上っ|移動し)てください)")
WITHDRAWN = re.compile(rf"{PREFIX}(?:は|が)(?:使用停止|廃止|運転休止|運転停止|利用停止)"
                       r"(?=と(?:な|し)|です|中|[、。]|$)")
PLACE = re.compile(rf"(?:駐車場|地下道|連絡通路|駅前広場|歩道橋|バスターミナル)(?:内|側)?(?:の)?"
                   rf"{JP_LIFT}を(?:ご利用|お使い)(?:ください|下さい|願います)")
JP_VETO = re.compile(r"場合を除|のみ|専用|荷物|搬入|業務|職員|仮に|もし|禁止|利用不可|できません|ではなく|"
                     r"工事中|故障|休止|使用停止|使えま|利用いただけま|点検中|以外|[？?]")
# Require a travel verb or direction and the instrumental form of 'lift'.
FI_LIFT = re.compile(r"(?<![\w-])([A-Z])-hissill[äa]\b")
FI_TRAVEL = re.compile(r"\b(?:pääse(?:t|e|tte)|kulku|kulje|jatka|mene|nouse|laskeudu|siirry)\b", re.I)
FI_VETO = re.compile(r"\b(?:e[init]|eivät|ette|älä|älkää|jos|paitsi|vain|ilman|rikki|suljettu|"
                     r"poissa|käyttökiellossa|huollossa|tavara\w*|henkilökun\w*)\b|\?", re.I)
DOWN = re.compile(r"\b(?:lift|elevator)\s+#?([A-Z]{0,3}[0-9]{1,5}[A-Z]?|[A-Z]) is down"
                  r"(?=[ \t]*(?:[.,;!]|$|until\b|due to\b|for (?:maintenance|repair)))", re.I)
UNCERTAIN = re.compile(r"\b(?:if|unless|when|while|whether|use|take|avoid|no|not|only|except|"
                       r"repaired|restored|returned|working|fixed|back in service|might|maybe|suppose)\b|\?", re.I)


def segments(text):
    return re.finditer(r"[^。\n！？.!;]+", text)


def recommendations(text):
    """Emit only spans from instructions. No lookup of places or equipment."""
    if "エレベータ" not in text and "-hissill" not in text:
        return
    for line in segments(text):
        s = line[0]
        if "エレベータ" in s and not JP_VETO.search(s) and text[line.end():line.end()+1] != "？":
            for m in JAPANESE.finditer(s):
                if m["key"] and PLACE_LABEL.search(s[:m.start()]):
                    continue
                field = "key" if m["key"] else "caption"
                code = unicodedata.normalize("NFKC", m[field])
                a, b = m.span(field)
                yield code, line.start()+a, line.start()+b, "caption" if m["caption"] else "label"
        if "-hissill" in s and not FI_VETO.search(s):
            for m in FI_LIFT.finditer(s):
                if (FI_TRAVEL.search(s[:m.start()]) or
                        re.match(r"\s+pääse(?:t|e|tte)\b", s[m.end():], re.I)):
                    yield m[1], line.start()+m.start(1), line.start()+m.end(1), "instrumental"


def mentions(text):
    for code, a, b, _ in recommendations(text):
        yield Mention(((code, a, b),), text[max(0, a-80):a], text[b:b+80], "", "", "native")


def apply(text, data, record):
    # A previous layer may already have voted for the letter in "exit C".
    # Demote only that occurrence, retaining any other explicit use of C.
    for key in list(data["model"]):
        a, b = data["evidence"][key]
        if (len(key) == 1 and key.isalpha() and (place := PLACE_LABEL.search(text, max(0, a-24), a))
                and (noun := re.match(r"[ \t]*" + JP_LIFT, text[b:]))
                and not any(hit["id"] == key for hit in data["conflicts"])):
            data["model"].remove(key)
            data["instruction_mentions"] = [
                hit for hit in data["instruction_mentions"] if hit["span"] != [a, b]]
            data["condition_spans"].append([place.start(), b+noun.end()])
    for code, a, b, form in recommendations(text):
        if code not in data["model"]:
            data["model"].append(code)
            data["evidence"][code] = [a, b]
            data.setdefault("explicit_forms", {})[code] = form
            for hit in list(data["affected"]):
                if hit["id"] == code:
                    record(data, code, hit["span"])
    if data.get("explicit_forms"):
        data["model"].sort()
    if "エレベータ" not in text and "is down" not in text.lower():
        return
    for line in segments(text):
        s = line[0]
        if "エレベータ" in s and not JP_VETO.search(s) and text[line.end():line.end()+1] != "？":
            for m in WITHDRAWN.finditer(s):
                if PLACE_LABEL.search(s[:m.start()]):
                    continue
                record(data, unicodedata.normalize("NFKC", m["key"]),
                       [line.start()+v for v in m.span("key")])
            if (PLACE.search(s) and not any(a < line.end() and line.start() < b
                                            for a, b in data["description_spans"])):
                data["description_spans"].append(list(line.span()))
        if "is down" in s.lower() and not UNCERTAIN.search(s):
            for m in DOWN.finditer(s):
                record(data, m[1].upper(), [line.start()+v for v in m.span(1)])
