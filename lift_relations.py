"""A masked, clause-level role model for equipment and wayfinding evidence.

Equipment identifiers, landmarks and publisher names never enter the classifier.
Offsets always refer to the unmodified notice, including full-width digits.
"""
from dataclasses import dataclass
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import unicodedata

import access_evidence
import lift_locations
import passenger_scope

WEIGHTS = Path(__file__).resolve().parent / "data" / "relation-model.json"
ROLES = ("other", "instruction", "closure", "offer")
# Acceptance margins are decision rules, not calibrated probabilities.
MIN_SCORE = 0.80
MIN_GAP = 0.60

def pattern(s):
    return re.compile(s, re.I)


def fold(text):
    # Expansions such as ⑪ -> 11 would invalidate every downstream offset.
    return "".join(norm if len(norm := unicodedata.normalize("NFKC", x)) == 1 else x for x in text)


@dataclass(frozen=True)
class Mention:
    start: int
    end: int
    units: tuple = ()       # (canonical code, absolute start, absolute end)
    place: tuple = ()       # absolute start, absolute end
    form: str = "after"


LIFT = r"(?:elevators?|lifts?|ascenseurs?|ascensores?|ascensori|ascensore|aufzüge?|aufzug|fahrstühle?|fahrstuhl|heis(?:en|ene)?|hiss(?:en|ar|arna)?)"
ID = r"(?:(?:[a-z]{1,3}-?)?\d{1,5}[a-z]?|[A-Z])"
MARK = r"(?:#|№|n(?:o|r|°|º)\.?|num(?:ber|éro|ero))"
SEP = r"(?:\s*(?:[,、・·&+]|(?:\band\b|\bor\b|\bet\b|\bund\b|\by\b|\bog\b|\boch\b))\s*(?:(?:and|or)\s+)?)"
# Latin IDs before a noun require explicit asset markers, never a bare bus,
# door, platform or quantity. Post-nominal groups can share a single marker.
TOKEN = rf"(?:{MARK}\s*)?{ID}(?![a-z0-9/-])"
SERIES = rf"{TOKEN}(?:{SEP}{TOKEN}){{0,15}}"
BEFORE = pattern(rf"(?<![\w#])(?P<group>{MARK}\s*{ID}(?:{SEP}{TOKEN}){{0,15}})\s+(?:passenger\s+)?{LIFT}\b")
AFTER = pattern(rf"\b{LIFT}\b\s*(?::\s*)?(?P<group>{SERIES})")
PART = pattern(rf"(?<![a-z0-9])(?:{MARK}\s*)?(?P<id>{ID})(?![a-z0-9/-])")
EAST_ID = r"(?:[a-z]{0,2}\d{1,4}[a-z]?|[a-z])"
EAST_LIST = rf"{EAST_ID}(?:\s*(?:,|、|・|·|と|及び|および|もしくは|または|및|와|과|及|和)\s*{EAST_ID}){{0,15}}"
EAST_UNIT = r"(?:号機|號機|호기|호\s*(?:엘리베이터|승강기)|[號号]\s*(?:電梯|电梯|升降機|升降机))"
EAST_LIFT = r"(?:エレベーター?|엘리베이터|승강기|電梯|电梯|升降機|升降机)"
EAST = pattern(rf"(?<![a-z0-9-])(?P<group>{EAST_LIST})\s*(?:{EAST_UNIT}(?:\s*{EAST_LIFT})?|(?:の\s*)?{EAST_LIFT})")
EAST_AFTER = pattern(rf"{EAST_LIFT}\s*(?:[「(【]\s*)?(?P<group>{EAST_LIST})\s*{EAST_UNIT}")
SIDE = r"(?:north(?:east|west)?|south(?:east|west)?|east|west|left|right|opposite|other|far|near|upper|lower|main|central)"
SITE = r"(?:entrance|exit|lobby|concourse|hall|bridge|gate|wing|platform|doors?|ticket office|ticket machines?|bus stop|information desk|escalators?|stairs)"
EN_PLACE = pattern(
    rf"\b(?:passenger\s+)?(?:elevators?|lifts?)\s+(?:(?:situated|located)\s+)?"
    rf"(?:on|in|by|at|near|beside|next to)\s+(?:the\s+)?(?P<place>{SIDE}\s+(?:side|end|{SITE})|{SITE})(?![\w-]|\s+\d)")
EN_PRE = pattern(rf"\b(?P<place>{SIDE}(?:\s+(?:side|end|{SITE}))?)\s+(?:passenger\s+)?(?:elevators?|lifts?)\b(?!\s*#?\d)")
JA_PLACE = pattern(
    r"(?P<place>(?:(?:[一-龯]{1,6})?正面|向かって|出入口|入口|入り口|玄関|改札口|出口|駅舎|建物|通路)?"
    r"(?:右手|左手|[東西南北左右]側|反対側|向かい側))"
    r"(?:にある|の)?(?:バリアフリー|乗用)?エレベーター?(?!\s*[(「]?\s*[\da-z])")
CODE_CHARS = pattern(r"(?<![a-z0-9])(?P<id>[a-z]{0,2}\d{1,4}[a-z]?|[a-z])(?![a-z0-9])")
NOT_EQUIPMENT = pattern(r"\b(?:platform|track|bus|route|train|floor|level|exit|gate|pier|line|door|room|apartment|terminal|stair|bay)\s*$")
ASSET_CONTEXT = pattern(LIFT + "|" + EAST_LIFT)
BREAK = pattern(r"(?<!\bno)(?<!\bnr)[.!?;。！？；\n]+|[ \t]*[|][ \t]*|,\s*(?=(?:please\s+)?(?:use|take|ride|利用して|utilisez|nehmen sie|benutzen sie)\b)")


def segments(text):
    start = 0
    for hit in BREAK.finditer(text):
        end = hit.start() + int(hit[0][0] in "?？")
        if start < end:
            yield start, end
        start = hit.end()
    if start < len(text):
        yield start, len(text)


def groups(clause, offset, *, lift_context):
    """Match disjoint mentions, keeping grouped codes attached to a single subject."""
    found = []
    for shape, extractor in (("before", BEFORE), ("after", AFTER), ("unit", EAST_AFTER),
                             ("unit", EAST), ("place", JA_PLACE), ("place", EN_PLACE), ("place", EN_PRE)):
        for match in extractor.finditer(clause):
            a, b = match.span()
            if any(a < m.end and m.start < b for m in found):
                continue
            if shape == "place":
                found.append(Mention(a, b, place=tuple(offset+x for x in match.span("place")), form=shape))
                continue
            if shape == "unit" and not lift_context:
                continue
            i, j = match.span("group")
            unit_re = CODE_CHARS if shape == "unit" else PART
            units = tuple((access_evidence.key(u["id"]), offset+u.start("id"), offset+u.end("id"))
                          for u in unit_re.finditer(clause, i, j))
            if not units or any(v.isalpha() and clause[lo-offset:hi-offset].islower()
                                for v, lo, hi in units):
                continue
            if shape == "unit" and any(v.isalpha() for v, _, _ in units) and not re.search(EAST_LIFT, match[0]):
                continue
            if shape == "after" and (re.match(r"\s*(?:kg\b|hours?\b|minutes?\b|people\b|[.]\d|:\d\d)", clause[j:], re.I)
                    or re.match(r" +[A-Z]{2}\b", clause[j:]) and clause[j:].split()[0] not in {"IS", "TO", "IN", "AT", "ON"}):
                continue
            found.append(Mention(a, b, units, form=shape))
    return sorted(found, key=lambda x: x.start)

# The same semantic dimensions apply to every supported word order. A match
# outside a subject's own clause is never a positive instruction for that subject.
ACTION = pattern(
    r"\b(?:use|take|board|ride|switch to|transfer to|go to|proceed to|can use|should use|may use|"
    r"utilisez|utiliser|empruntez|emprunter|prenez|utilizar|utilice|utilicen|use el|tome|tomar|prendere|utilizzate|usare|utilizzare|"
    r"nutzen|benutzen|nehmen|verwenden|benytt|bruk|ta|använd)\b(?:\s+(?:sie|bitte|instead|only|the|our|either|both|other|alternative|accessible|"
    r"an?|der|den|les?|la|des|el|los|il|gli|un|l['’]|den|det|andre|andra|en|to|north|south|east|west)){0,5}[\s'’:-]*$"
    r"|(?:改搭|搭乘|改乘|使用|請搭|请搭|改用|대체운행\s*(?:승강기|엘리베이터)?)\s*[:：]?\s*$")
ASIAN_USE = pattern(
    r"^[^。！？;]{0,20}?(?:ご?(?:利用|使用)(?:ください|下さい|願い|お願い|いただ(?:き|くことができ|けます)|頂き|になれ|して)|"
    r"(?:まで|階へ|階に)(?:お越し|お上[がり]|お進み|おいで)|"
    r"(?:로|으로)\s*(?:갈아타|이동|오르)|(?:을|를)\s*(?:이용하(?:세|시)|탑승)|ご利用いただくことができ)")
WEST_DOWN = pattern(
    r"\b(?:out[\s-]+of[\s-]+(?:service|operation|order|commission)|off[ -]?line|shut down|"
    r"unavailable|closed|not (?:operating|in (?:service|operation)|available|working)|broken|"
    r"hors service|indisponible|en panne|fuera de (?:servicio|uso)|fuori (?:uso|servizio)|"
    r"außer betrieb|ausser betrieb|gesperrt|defekt|ute av drift|ur funktion|avstängd)\b")
EAST_DOWN = pattern(r"使用できません|利用できません|使用不可|利用不可|運転を?停止|停止(?:中|状態|いたし|します|とな|です)|運転休止|"
                    r"故障|運行停止|運休|停止予定|停止工事|運行休止|이용불가|운행\s*(?:일시\s*)?중[단지]|"
                    r"운행\s*정지|暫停(?:使用|服務)|暂停使用|停止服務|停用")
PRE_DOWN = pattern(r"(?:\b(?:closure of|out of service|closed|hors service|außer betrieb|fermeture de|"
                   r"avaria|fuori servizio|gesperrt|stengt|ute av drift)\b|運転停止|"
                   r"(?:使用停止|運転休止|利用停止|停止対象|운행중단|보수\s*승강기|이용불가\s*일정은))\s*[:：\-–]?\s*(?:the\s+)?$")
PUBLIC = pattern(r"\b(?:for (?:use by (?:the )?)?(?:our |all )?(?:customers?|passengers?|riders?|visitors?|public|travell?ers?|guests?|patrons?)"
                 r"(?:['’]s?)?(?:\s+use)?|to (?:all )?(?:customers?|passengers?|the public|riders?|travell?ers?|visitors?))\b")
OPEN = pattern(r"\b(?:in (?:full )?(?:service|operation)|available|operational|open|working|running|accessible)\b")
RESTORED = pattern(r"\b(?:reopen\w*|restored|resumed|back (?:in|to)|was|were|previously|no longer|has been repaired|"
                   r"returned to|cancell?ed|postponed|wieder|rétabli)\b|再開|復旧|見合わせを解除|再開|정상운행")
NOT = pattern(r"\b(?:never|avoid|do not|don['’]t|cannot|must not|should not|not to|no access|please refrain|"
              r"not (?:closed|out|for|open|recommended|available|to be used)|ne pas|nicht|kein\w*|no usar|no utilice|ikke|inte)\b|"
              r"(?:禁止|できません|利用しない|使用しない|ご遠慮|不要|請勿|请勿|불가|금지)")
RESTRICT = pattern(r"\b(?:staff|employees?|crew|personnel|contractors?|authorized|authorised|freight|goods|cargo|deliveries|"
                   r"service personnel|emergency|maintenance only|equipment only|baggage only|waste|supplies|materials?|loading)\b|"
                   r"業務用|作業員|職員|従業員|搬入|搬出|貨物|関係者|配達|業者|荷物|専用|직원|화물|員工|货物|貨運")
CONDITIONAL = pattern(r"\b(?:if|unless|until|except|only|provided|may be|might|could|would|should .* fail|"
                      r"suppose|example|whether|possibly|test|training|proposal|planned|simulation|when|"
                      r"falls|wenn|sauf|si|solo|nur|kun|endast|dersom|hvis)\b|[?？]|限り|場合|のみ|になった際|必要|若|如需|僅限|限於|일 경우")
UNRELATED = pattern(r"\b(?:door|exit|street|hall|bridge|gate|concourse|platform|path|entrance|walkway|tunnel|"
                    r"car park|office|footpath|lobby|escalator|track|road|stairs|route|counter|floor|station)\b")
CONTRAST = pattern(r"\b(?:but|although|except|whereas|while|instead of|rather than|instead use|however|because|since)\b|ただし|代わりに|ですが|ので|ため")
RESTRICT_HEAD = pattern(r"(?:staff|employees?|crew|freight|goods|deliveries|contractors?|personnel)(?: only)?[:：]?|職員専用|業務用|貨物専用|作業員専用")
PUBLIC_HEAD = pattern(r"(?:passengers?|riders?|customers?|visitors?|public)(?: use)?[:：]?|一般用|一般旅客|旅客用")


def signals(left, right, restricted=False):
    """Predicate features are typed and directional. Text and ID values are dropped."""
    features = {"bias"}
    before = left.rstrip()
    after = right.lstrip()
    # Do not let e.g. 'lift 4 near gate 2 is closed' borrow the gate's state.
    # A balanced parenthetical location is an adjunct, not a second predicate.
    head = re.sub(r"^\([^()\n]{1,90}\)\s*", "", after)
    tail = CONTRAST.split(head, 1)[0]
    state = WEST_DOWN.search(tail[:90]) or EAST_DOWN.search(tail[:50])
    if ACTION.search(before):
        features.add("imperative")
    if ASIAN_USE.search(after):
        features.add("direction")
    if PRE_DOWN.search(before):
        features.add("outage_heading")
    if state:
        features.add("outage")
        if UNRELATED.search(tail[:state.start()]) or re.search(r"\b(?:leads? to|to reach|near|when|that|whose|for the)\b", tail[:state.start()], re.I):
            features.add("attachment")
    if OPEN.search(tail):
        features.add("working")
    if PUBLIC.search(tail):
        features.add("public")
    if re.search(r"\b(?:available|open)\s+(?:with service|to floors?|as (?:an?|the) alternative)\b", tail, re.I):
        features.add("substitute")
    section = before + " " + after
    if RESTORED.search(section):
        features.add("historical")
    if NOT.search(section) and not state:
        features.add("negative")
    if restricted or RESTRICT.search(section):
        features.add("restricted")
    if (CONDITIONAL.search(section) or re.search(r"\b(?:may (?:both |also |still )?be|nicht|war|kein|nie|not (?:be|closed|out of|unavailable|shut|broken|off[ -]?line))\b|"
                                                  r"しない|しません|取消|見合わせ|ではありません|以外|開始後|延期|中止", section, re.I)):
        features.add("conditional")
    if re.search(r"\b(?:will|shall|is|are|has|remains?|service)\b", tail, re.I):
        features.add("predicate")
    return frozenset(features)


def scores(features, weights):
    logits = [sum(w.get(k, 0.) for k in sorted(features)) for w in weights]
    exp = [math.exp(v-max(logits)) for v in logits]
    return [v/sum(exp) for v in exp]


@lru_cache(maxsize=1)
def model():
    data = json.loads(WEIGHTS.read_bytes())
    if data["roles"] != list(ROLES):
        raise ValueError("Incompatible relation model")
    return data["weights"]


def classify(features, weights=None):
    values = scores(features, model() if weights is None else weights)
    first, second = sorted(range(len(values)), key=values.__getitem__, reverse=True)[:2]
    role = ROLES[first]
    if values[first] < MIN_SCORE or values[first]-values[second] < MIN_GAP:
        return "other"
    if "conditional" in features or "historical" in features:
        return "other"
    if role == "closure":
        if "attachment" in features or not features.intersection({"outage", "outage_heading"}):
            return "other"
    elif role != "other":
        if features.intersection({"negative", "restricted", "outage", "outage_heading"}):
            return "other"
        if role == "instruction" and not features.intersection({"imperative", "direction"}):
            return "other"
        if role == "offer" and ("working" not in features or not features.intersection({"public", "substitute"})):
            return "other"
    return role

HEADING = pattern(r"(?:out of service|unavailable|closed lifts?|closures?|service interrompu|hors service|"
                  r"ascenseurs? indisponibles?|außer betrieb|gesperrt|fuori servizio|運転停止|利用停止|운행중단)\s*[:：]?")
UNIT_BOUNDARY = pattern(r"\s+(?:and|but|while|or|then|whereas|et|und|og|y)\s+|[,、]\s*")
OFFER_CONTEXT = pattern(r"\b(?:out[\s-]+of[\s-]+(?:order|service)|unavailable|closed|off[ -]?line|shut down)\b")
RANGE_MARK = pattern(r"[-〜～~–—]\s*$")
SPLIT_SCOPE = pattern(r"\b(?:north|east|south|west|main|upper|lower)\s+(?:tower|building|wing|terminal|line)\b")
LOCAL_HEADER = pattern(r"\b(?:loading dock|freight|delivery|deliveries|staff only|employees only|goods only)\b")
BRANCH = pattern(r"\b(?:if|when|once|unless|until|such as|for example)\s+(?:the\s+)?$")


def analyze(text, weights=None):
    value = fold(text)
    if not ASSET_CONTEXT.search(value):
        return
    context = bool(re.search(EAST_LIFT, value))
    heading = restricted = False
    multiple_areas = len(set(hit[0].casefold() for hit in SPLIT_SCOPE.finditer(value))) > 1
    previous_end = 0
    for start, end in segments(value):
        gap = value[previous_end:start]
        previous_end = end
        if gap.count("\n") > 1 or "|" in gap:
            restricted = heading = False
        sentence = value[start:end]
        label = sentence.strip()
        if not label:
            continue
        if (RESTRICT_HEAD.fullmatch(label) or (label.isupper() and LOCAL_HEADER.search(label))
                or re.fullmatch(r"no (?:public|passenger) access[:：]?", label, re.I)):
            restricted, heading = True, False
            continue
        if PUBLIC_HEAD.fullmatch(label) or re.fullmatch(r"(?:public lifts|passenger access|(?:hall|wing|level|zone) \w+)", label, re.I):
            restricted, heading = False, False
            continue
        if HEADING.fullmatch(label):
            heading = True
            continue
        mentions = groups(sentence, start, lift_context=context)
        for index, m in enumerate(mentions):
            prev = mentions[index-1].end if index else 0
            limit = mentions[index+1].start if index+1 < len(mentions) else len(sentence)
            left, right = sentence[prev:m.start], sentence[m.end:limit]
            # In a list or coordinated clause, don't carry one lift's state
            # through the next verb. An absent verb is safer than a guessed one.
            alternative_subject = bool(index and re.fullmatch(r"\s*or\s*", left, re.I))
            if index:
                parts = UNIT_BOUNDARY.split(left)
                left = parts[-1] if len(parts) > 1 or BRANCH.search(left) else ""
            if limit < len(sentence):
                breaks = list(UNIT_BOUNDARY.finditer(right))
                if breaks:
                    right = right[:breaks[-1].start()]
            if heading and left.strip().lower() in ("", "the", "le", "les", "de", "der"):
                left = "out of service"
            # Keep an intervening landmark separate from the plural predicate.
            predicate = right
            if m.place and re.search(r"\b(?:lifts|elevators)\b", sentence[m.start:m.end], re.I):
                predicate = re.sub(r"^ of the (?:building|station|terminal), (?:near|by|beside|next to) "
                                   r"[^,;]{1,60}?(?=,? are\b)", "", right, flags=re.I)
            features = signals(left, predicate, restricted)
            if restricted:
                features = features | {"private_section"}
            if alternative_subject:
                features = features | {"conditional"}
            role = classify(features, weights)
            # Guard against unrelated availability lists, rooms, counts, range
            # endpoints and arbitrary labels in an equipment directory.
            if role == "offer" and (multiple_areas or not OFFER_CONTEXT.search(value) or
                                    not re.search(r"\b(?:elevators?|lifts?)\b", sentence, re.I)):
                role = "other"
            if m.form == "unit":
                # Dedicated range, Chinese and date readers already own these
                # structures. Never re-admit a single endpoint or a caption.
                body = sentence[m.start:m.end]
                if (RANGE_MARK.search(sentence[:m.start]) or re.search(r"供用開始後|同時停止|電梯|电梯|升降機|升降机|"
                    r"エスカレーター?|発電機|에스컬레이터|만약|호기\s*(?:~|에서)|しない|しません|場合|工事中|利用不可の|休止中の|"
                    r"停止中の|荷物用|業務用|専用|貨物用|禁止|未定|延期|中止|休止中、|[〜~–—]", sentence)
                    or re.search(r"(?:出口|入口|区画|ゲート|階|番線|改札|月台|路線|乗り場|番ホーム)\s*$", left)
                    or re.search(r"(?:号機|호기)$", body) and not re.search(EAST_LIFT, body)
                    and not (re.search(r"호기", body) or re.search(EAST_LIFT, left))):
                    role = "other"
                if role == "instruction" and (not re.search(r"利用|使用|搭乗|갈아타|이동|이용|탑승", right)
                                               or re.search(r"이용하지|금지|禁止|出入口|見合わせ|停止|廃止", sentence)):
                    role = "other"
            if m.form == "after" and (re.match(r"\s*(?:[-~–—]|to\s+\d)", right, re.I)
                    or (role == "instruction" and not re.search(r"#|\bn[oº°]\.?", sentence[m.start:m.end], re.I))):
                role = "other"
            if m.form == "before" and NOT_EQUIPMENT.search(left):
                features = features | {"non_asset"}
                role = "other"
            if m.form == "unit" and re.match(r"\s*(?:\d+[台基]|[のはが]?(?:定員|積載量))", right):
                role = "other"
            yield m, role, features, [start, end]
        heading = False


def apply(text, data, record):
    """Fuse exact evidence only. Keep the existing date, movement and access checks."""
    additions, closures, excluded = [], [], []
    mentions = list(analyze(text))
    closure = bool(data["affected"]) or any(role == "closure" for _, role, _, _ in mentions)
    for m, role, features, span in mentions:
        if role == "offer" and not closure:
            continue
        if m.place:
            if role not in ("instruction", "offer"):
                continue
            a, b = m.place
            if text[a:b].casefold() == "other":
                continue
            points = data.setdefault("access_points", [])
            if any(span[0] <= x["place"][0] < span[1] for x in points):
                continue
            if any(span[0] <= x["span"][0] < span[1] for kind in ("staff", "goods", "purpose_limits")
                   for x in data.get(kind, [])):
                continue
            points.append(dict(span=span, place=[a, b], key=lift_locations.key(text[a:b]), restriction=False))
            if role == "offer":
                data.setdefault("offered_places", []).append(points[-1]["key"])
            if not any(i <= a and j >= b for i, j in data["description_spans"]):
                data["description_spans"].append(span)
            continue
        pairs = [(unit, [a, b]) for unit, a, b in m.units]
        if role == "closure":
            closures.extend(pairs)
        if role in ("instruction", "offer"):
            # A pre-existing normalization or a parenthesized alias at the same
            # mention must not create another candidate (e.g. L7-8 vs L78).
            if any((v != k and (pos == data["evidence"][v] or
                     (v == "L"+k and re.match(r"\s*\(L"+re.escape(k)+r"\)", text[pos[1]:], re.I))))
                   for k, pos in pairs for v in data["model"]):
                continue
            if data.get("work_windows") or data.get("work_windows_overlap") or data.get("lift_ranges"):
                continue
            if any(i <= p[0] < j for _, p in pairs for i, j in
                   (v["span"] for v in data.get("purpose_limits", []))):
                continue
            if any(p == v["span"] for _, p in pairs for kind in
                   ("warnings", "staff", "goods", "maintenance", "excluded", "review_only") for v in data.get(kind, [])):
                continue
            if any(unit == hit["id"] for unit, _ in pairs for hit in data.get("review_only", [])):
                continue
            additions.extend(pairs)
            if role == "offer":
                data.setdefault("offered_units", []).extend(key for key, _ in pairs)
        # An explicit denial on the same occurrence overrides a loose match to
        # the last member of a preposed list. Preserve independent occurrences.
        elif ("private_section" in features or
              m.form == "before" and (role == "closure" or features & {"negative", "restricted", "non_asset"})):
            excluded.extend(pairs)
        elif m.form == "unit" and re.fullmatch(r"\s*[0-9０-９]+\s+エレベーター?の(?:使用|利用)制限\s*", text[slice(*span)]):
            excluded.extend(pairs)
    if excluded:
        passenger_scope.unasserted(data, excluded)
        data["instruction_mentions"] = [r for r in data["instruction_mentions"] if (r["id"], r["span"]) not in excluded]
    for code, pos in additions:
        passenger_scope.suggest(data, [(code, pos)])
    for code, pos in closures:
        if not any(pos[0] < x["span"][1] and pos[1] > x["span"][0] for x in data["affected"]):
            record(data, code, pos)
            data.setdefault("closure_links", []).append(pos)
    if additions:
        data["model"].sort()
        for row in data["affected"]:
            if row["id"] in data["model"]:
                record(data, row["id"], row["span"])
    data["description_spans"].sort()
    return data


def compare_offers(source, result):
    """Distinguish choosing one offered option from introducing an unsupported one."""
    offered = set(source.get("offered_units", ())) & set(result["source"])
    proposed = set(result["draft"])
    locations = result.get("places", {})
    if result["status"] == "hold" or result.get("phase_check") or result.get("assignment"):
        return
    if (offered and proposed and offered == set(result["source"]) and not locations
            and not source.get("condition_spans") and not result.get("changed_cautions")):
        result["offer_check"] = "unlisted" if proposed - offered else "listed"
    elif (source.get("offered_places") and not offered and not proposed and
          not result["source"] and locations and not locations.get("omitted")):
        left, right = locations["source"], locations["draft"]
        if not right:
            result["offer_check"] = "missing_place"
        elif len(left) == len(right) == 1:
            result["offer_check"] = "same_place" if left == right else "different_place"
    if "offer_check" in result:
        result["hold"] = True
