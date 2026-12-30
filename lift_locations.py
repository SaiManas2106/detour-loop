"""Locate an unnumbered passenger lift in an instruction, without changing any ID.

Capture the distinguishing words inside a positive instruction. Keep source
offsets and let the existing editor compare places separately from equipment.
"""
import re
import unicodedata

SENTENCE = re.compile(r"[^\n。！？；.!?;]+[?？]?")
NEGATIVE = re.compile(
    r"\b(?:never|not|cannot|avoid|no|if (?:you|passengers) (?:can |could )?(?:use|take)|if you can|whether|don't|staff|employees?|crew|personnel|goods|"
    r"freight|deliveries|maintenance|contractors?|closed|unavailable|out of (?:order|service)|"
    r"inte|ej|ikke|kun|endast|stängd|stengt|ur funktion|avstängd|ud af drift|ute av drift|avstengt|ute ur drift|personal|ansatte|"
    r"nicht|kein\w*|gesperrt|außer betrieb|personal|pas|jamais|hors service|fermé\w*|"
    r"interdit\w*|cerrad[oa]s?|nunca|aver[ií]a|fuera de servicio)\b|"
    r"[?？]|禁止|無需|无需|若使用|如使用|請勿|请勿|勿用|不可|不得|無法|无法|不要|僅供|仅供|貨梯|货梯|員工|员工|工作人員|工作人员|貨運|货运|職員|"
    r"停止使用|暫停使用|暂停使用|停用|故障|維修|维修|施工|點檢|点検|使用禁止|職工|"
    r"スタッフ|業務用|荷物用|工事中|利用でき|利用しない|使用しない|利用不可|運転休止",
    re.I,
)
# For an outage followed by a comma and a new imperative, inspect the new
# instruction separately. Do not lose a negation or subject before a comma.
CJK = re.compile(
    r"(?:[敬煩烦]?[請请](?:您|旅客|乘客)?(?:改|轉|转)?|(?:建議|建议)(?:改)?|改)"
    r"(?:使用|利用|搭乘|乘坐|搭|乘|用|走|至|往|前往|經由|经由)\s*"
    r"(?P<place>(?:(?:車站|车站|站內|站内|大廳|大厅|站廳|站厅|月[台臺]|站台|通道|道路|馬路|马路|"
    r"大樓|大楼|廣場|广场|入口|出口|閘門|闸门)(?:的)?)?"
    r"(?:對側|对侧|對面|对面|另一[側侧邊边端]|另[側侧]|相反[側侧]|[東东西南北左右前後后][側侧邊边端方]|"
    r"(?:第?[A-ZＡ-Ｚ]?[0-9０-９]{1,3}[A-ZＡ-Ｚ]?[號号]?|[A-ZＡ-Ｚ])"
    r"(?:出入口|出口|入口|月[台臺]|站台)(?:旁[邊边]?|附近|外|內|内|[側侧])?|"
    r"(?:售票[機机處处口]|服務台|服务台|詢問[處处]|问讯处|[東东西南北](?:門|门|出口|入口)|"
    r"驗票口|检票口|改札口|閘[門口]|闸[门口])(?:旁[邊边]?|附近|外|內|内|對面|对面)?))"
    r"\s*[的之]?\s*(?:無障礙|无障碍|客用)?(?:電梯|电梯|升降機|升降机|直梯|垂直電梯|垂直电梯)"
    r"(?!\s*[(（]?\s*(?:[A-Za-zＡ-Ｚ]|[0-9０-９]|[①-⑳]))"
)
JAPANESE = re.compile(
    r"(?P<place>(?:[一-龯]{1,5}(?:棟|館)の?)?(?:(?:改札口?|ホーム|駅舎|通路|駅前広場|コンコース|道路|連絡通路|[東西南北]口)の)?"
    r"(?:反対側|向かい側|もう一方|[東西南北左右]側|[東西南北]口(?:側|付近|近く)?|"
    r"(?:[A-ZＡ-Ｚ]?[0-9０-９]{1,3}(?:番出口|番線|番のりば)|券売機|改札口|案内所)(?:付近|側|脇|の横|の隣|近く)?))"
    r"(?:にある|の)?(?:バリアフリー)?エレベーター?を(?:ご)?(?:利用|使用)(?:ください|下さい|願います|お願いします|いただけます|して(?:ください|下さい))"
)
# Landmarks are syntactic categories. No station dictionary or route identifiers.
SIDE = r"(?:north|south|east|west|left|right|opposite|other|far|near|main|upper|lower|central)"
SITE = (r"(?:ticket (?:machines?|office|hall|gates?|barriers?)|information (?:desk|counter)|"
        r"service (?:desk|counter)|entrance|exit|concourse|hall|lobby|bridge|gate|gates|"
        r"stairs|steps|escalators?|platform|station|building|library|street|road|car park|bus stop)")
EN = re.compile(
    r"\b(?:use|take|board|switch to|go to)\s+(?:the\s+)?(?:other\s+|alternative\s+)?"
    r"(?:accessible\s+)?(?:lift|elevator)\s+(?:(?:located|situated)\s+)?"
    r"(?P<relation>next to|across from|opposite|beside|near|at|by|in|on)\s+(?:the\s+)?"
    r"(?P<place>(?:" + SIDE + r"\s+(?:side|end)(?:\s+of\s+(?:the\s+)?" + SITE + r")?|"
    r"(?:" + SIDE + r"\s+)?" + SITE + r"(?:\s+(?:[a-z]?\d{1,3}[a-z]?|[a-z]))?))"
    r"(?=\s*$|[,):]|\s+(?:to|then|and|for|when|instead|towards?|if|from|before|until|only|during)\b)", re.I)
NORDIC = re.compile(
    r"\b(?:använd|ta|tag|benytt|anvend|bruk|benyt|brug|hänvisas till|henvises til)\s+"
    r"(?:den (?:andra|andre|anden) )?(?:hissen|heisen|elevatoren|liften)\s+"
    r"(?:vid|ved|på|i|intill|bredvid|nära|nær)\s+(?P<place>"
    r"(?:(?:den|det)\s+)?(?:motsatt[ae]?|modsat(?:te)?|andra|andre|anden|norra|södra|östra|västra|"
    r"nord(?:re|lige)?|søndre|sør(?:lige)?|øst(?:re|lige)?|vest(?:re|lige)?)\s+"
    r"(?:sid[ae]n?|[ie]ng[åa]ng(?:en)?|utgången|utgangen|udgangen|entrén|enden)|"
    r"(?:spår|spor|perrong|plattform|utgång|utgang|udgang)\s+[a-z]?\d{1,3}[a-z]?|"
    r"biljett(?:hallen|automaten)|billettautomaten|billethallen|huvudentrén|huvudingången)\b", re.I)
GERMAN = re.compile(
    r"\b(?:benutzen|nutzen|nehmen|verwenden)\s+(?:sie\s+)?(?:bitte\s+)?(?:den\s+)?(?:anderen\s+)?"
    r"(?:aufzug|lift|fahrstuhl)\s+(?:auf der|am|beim|an der|neben dem|bei der|zum)\s+"
    r"(?P<place>(?:gegenüberliegenden|anderen|westlichen|östlichen|nördlichen|südlichen)\s+seite|"
    r"(?:nord|ost|süd|west|haupt)?(?:eingang|ausgang)|(?:gleis|bahnsteig)\s+[0-9]{1,3}[a-z]?)\b", re.I)
ROMANCE = re.compile(
    r"\b(?:(?:utilisez|utiliser|empruntez|emprunter|prenez|prendre)\s+l['’]ascenseur\s+"
    r"(?:situé\s+)?(?:côté|près de|à côté de|face à|en face de|du côté de|au)\s+|"
    r"(?:use|usen|utilice|utilicen|utilizar|tome|tomen)\s+el ascensor\s+(?:situado\s+)?"
    r"(?:junto a|al lado de|frente a|en|del lado|del)\s+)"
    r"(?P<place>(?:la |le |el |l['’])?(?:sortie|salida|entrada|accès|entrée|hall|gare|"
    r"quai|andén|billetterie|taquilla|rue|nord|sud|norte|sur|est|ouest|este|oeste)"
    r"(?:\s+(?:nord|sud|est|ouest|norte|sur|este|oeste|\d{1,3}[a-z]?))?)\b", re.I)
PATTERNS = (CJK, JAPANESE, EN, NORDIC, GERMAN, ROMANCE)

# Descriptions that identify a place by direction or by a named structure.
# Preserve a quoted noun phrase instead of trying to resolve it to a station.
DIRECTION = re.compile(
    r"\b(?:use|take|board|switch to|go to)\s+(?:the\s+)?"
    r"(?:(?:other|alternative|operating|working|available|in[- ]service|accessible)\s+){0,2}"
    r"(?P<place>(?:(?:north|south|east|west|north[- ]?east|north[- ]?west|south[- ]?east|south[- ]?west)"
    r"[- ]?bound|inbound|outbound|upward|downward|uptown|downtown|city[- ]bound|"
    r"(?:north|south|east|west|upper|lower)[- ]side))\s+(?:lift|elevator)\b"
    r"(?!\s*(?:[#№(]|[0-9]|(?:no\.?|number|id|[a-z])\b))", re.I)
STRUCTURE = re.compile(
    r"(?:^|[、,：: \t]|[はにや])"
    r"(?P<place>[一-龯ァ-ヶー々Ａ-ＺA-Z０-９0-9]{0,20}"
    r"(?:歩道橋|連絡橋|跨線橋|駅ビル|自由通路|地下通路|地下道|連絡通路|駅前広場|通路|ターミナル|改札口)"
    r"(?:[東西南北左右]側|付近|脇)?)"
    r"(?:にある|に設置の|内の|の)(?:バリアフリー)?エレベーター?を(?:ご)?(?:利用|使用)"
    r"(?:ください|下さい|願います|お願いします|いただけます|して(?:ください|下さい))")
STREET = re.compile(
    r"(?i:\b(?:benutzen|nutzen|nehmen|verwenden)\s+(?:sie\s+)?(?:bitte\s+)?(?:den\s+)?(?:anderen\s+)?"
    r"(?:aufzug|lift|fahrstuhl)\s+(?:und\s+(?:(?:die|den)\s+)?(?:zugänge|eingang|ausgang|treppe)\s+)?"
    r"(?:an|in|am|beim|an der|in der|in die|zum|zur|neben der|bei der)\s+)"
    r"(?P<place>[A-ZÄÖÜ][a-zA-ZÄÖÜäöüß-]{1,39}(?i:straße|strasse|platz|brücke|weg|allee|gasse|damm|ufer))\b")
NAMED = (DIRECTION, STRUCTURE, STREET)


# An instruction can be a short direction ending in a floor and a destination
# particle. Keep the entrance relation, never the floor, as the location.
ENTRANCE = re.compile(
    r"(?P<place>(?:(?:[東西南北裏]|正面)?(?:出入口|入口|入り口|出入り口|玄関|出口|改札口?|"
    r"案内所|受付|エントランス|ロビー|ホール|正面|改札外|改札内|券売機|階段|通路|売場)|"
    r"[東西南北]口)(?:に向かって|から見て|の)?[、 ]?"
    r"(?:[左右](?:手側?|側|脇|隣|横)|[東西南北]側|すぐ[左右]|横|脇|隣|そば|付近|向かい(?:側)?|正面))"
    r"(?:にある|に設置された|の)?(?:車いす対応|バリアフリー)?エレベーター?"
    r"(?:を(?:ご)?(?:利用|使用)(?:ください|下さい|願います|お願いします|いただけます|して(?:ください|下さい))"
    r"|を(?:お使いください|使ってください|使う(?=\s*$))|で(?:地下|地上|Ｂ|B)?"
    r"(?:[0-9０-９]{1,2}|[一二三四五六七八九十]{1,3})(?:階|[FＦ])(?:へ|まで)"
    r"(?:お越しください|お上がりください|お進みください|上がります|下ります)?(?=\s*(?:[。！、]|$)))")


def key(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def find(text, patterns=PATTERNS):
    """Yield spans over the original string. Do not cross a sentence boundary."""
    restricted = False
    for part in SENTENCE.finditer(text):
        line = part[0].strip()
        if re.fullmatch(r"(?:(?:staff|employees?|freight|goods|deliveries|personnel|crew)(?: only| (?:lift|elevator)s?)?|職員専用|業務用|作業員専用|員工專用|员工专用|貨物專用|货物专用)[:：]?", line, re.I):
            restricted = True
            continue
        if restricted and (re.fullmatch(r"(?:(?:passengers?|public|visitors?)(?: (?:lift|elevator)s?)?|一般用|一般旅客|旅客用|乘客)[:：]?", line, re.I)
                           or text[max(0, part.start()-2):part.start()] == "\n\n"):
            restricted = False
        if restricted or not line or len(line) > 540 or "|" in line:
            continue
        for pattern in patterns:
            for hit in pattern.finditer(part[0]):
                body = part[0]
                if pattern is CJK:
                    prefix = body[:hit.start()]
                    # A closed first lift can precede the instruction in the same sentence.
                    if (prefix.rstrip().endswith(("，", ",")) and re.search(r"暫停|暂停|停用|故障|維修|维修|施工", prefix)
                            and not re.search(r"員工|员工|工作人員|工作人员|貨運|货运|職員|禁止|請勿|请勿", prefix)):
                        body = body[hit.start():]
                if NEGATIVE.search(body) or (pattern in (JAPANESE, STRUCTURE, ENTRANCE) and
                        re.search(r"(?:ない|不可|ません|お控え|お断り)", body[hit.end():])):
                    continue
                if pattern in (EN, DIRECTION) and re.search(r"\b(?:example|suppose|might|could|would)\b", body, re.I):
                    continue
                if pattern is ENTRANCE and re.search(
                        r"搬入|搬出|専用|荷物|貨物|配達|業者|従業員|関係者|緊急|停止|閉鎖|休止|禁止|運休|使え|故障|通行止|工事|保守|職員|不要|限り", body):
                    continue
                if pattern in NAMED and re.search(
                        r"\b(?:mustn't|can't|shouldn't|shouldn’t|unless|never|avoid|niemals|nur|außer|"
                        r"gesperrt|defekt|geschlossen|stillgelegt)\b|専用|利用を控|立入禁止|使えません", body, re.I):
                    continue
                a, b = hit.span("place")
                if pattern is EN and hit["relation"].casefold() in ("across from", "opposite"):
                    a = hit.start("relation")
                if pattern is ROMANCE:
                    relation = re.search(r"(?:face à|en face de|frente a)\s+$", part[0][hit.start():a], re.I)
                    if relation:
                        a = hit.start() + relation.start()
                start = part.start()
                left = a if pattern is STRUCTURE else hit.start()
                yield dict(span=[start+left, start+hit.end()], place=[start+a, start+b],
                           key=key(part[0][a:b]), restriction=bool(re.search(r"\b(?:only if|only when|until|only with)\b|僅限|限於|仅限", body, re.I)))


def apply(text, data, patterns=PATTERNS):
    """Supplement missing places only. Preserve previous evidence and every numeric output."""
    for candidate in find(text, patterns):
        a, b = candidate["place"]
        points = data.setdefault("access_points", [])
        if any(a < q["place"][1] and q["place"][0] < b for q in points):
            continue
        points.append(candidate)
        i, j = candidate["span"]
        if not any(i < end and start < j for start, end in data["description_spans"]):
            data["description_spans"].append([i, j])
    data["description_spans"].sort()
    return data
