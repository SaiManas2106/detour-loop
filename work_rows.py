"""Read dated lift rows only when a nearby notice explicitly limits operation."""
import re

from access_evidence import guard
from clause_reader import WIDE
from japanese_works import DATE, LIFT, NONPUBLIC, OTHER, PARTIAL, units
from qualified_lifts import unasserted


LIFT_NAME = re.compile(LIFT, re.I)
SWITCH = re.compile(OTHER + r"|エスカレータ|換気扇|駐車場設備|工事説明会|予備日|照明器具|空調設備|非常用発電", re.I)
REJECT = re.compile(r"中止となり|見送り|延期|取り?消|解除|(?:工事|点検|作業).{0,8}中止|復旧|再開|"
                    r"一部の階|不停止|工事完了|終了|予定は|の場合|可能性|を除|以外|中止しません|[?？]")
OUTAGE = re.compile(r"(?:ご?利用|使用|運転|運行|サービス|稼働)(?:が|を|は)?(?:一時)?"
                    r"(?:停止|中止|休止|不可|できません|できない|になれません|いただけません)|"
                    r"(?:終日|一時|完全に)(?:停止|休止)|運休期間|停止期間|休止日時|休止予定|停止日時")
LIMITED_BANK = re.compile(r"([0-9]+)(?:基|台)(?:のうち|中)([0-9]+)(?:基|台)(?:のみ|だけ)(?:利用|使用|稼働|運転)")
SUFFIX = re.compile(r"^[ )】」〉]*?(?:は|が|を|の|について)?[ :、]*(?:(?:一時|当面の間|終日) *)?"
                    r"(?:ご?利用|使用|運転|運行|稼働)(?:を|が|は)?(?:一時)?"
                    r"(?:停止|中止|休止|不可|できません|いただけません|になれません)(?!しな|しません|の解除)")
ONLY = re.compile(r"^[ )】」〉]*(?:は|が)?(?:のみ|だけ)(?:の|が)?(?:稼働|運転|運行|利用可能|使用可能)"
                  r"(?=中|とな|です|して|し[まて]|[、。 ]|$)")
DIRECTION = re.compile(r"(?:で|から|より|へ)(?:お越し|来[館庁場院]|おいで|向かう|ご来|ご利用)(?:に|の|され|いただ|する|に[なっ])?"
                       r".{0,14}(?:方|場合)|(?:階|フロア|方面|行き).{0,15}(?:専用|ご利用の方)|"
                       r"(?:をご利用|にお越し)(?:になる|の|される)(?:お客|利用|方)")
ROW_GAP = re.compile(r"^[\s|:・※）)】]*(?:は|の)?(?:\([^()\n]{1,28}\))?[\s|:・]*"
                     r"(?:(?:工事|作業|点検|休止|停止|運休)?(?:期間|日時|日程|日))?[\s|:]*$")


def row_date(text, end):
    """Match a date in the same row or on the single next line, never borrow another unit's date."""
    tail = text[end:end+74]
    date = DATE.search(tail)
    if not date:
        return
    gap = tail[:date.start()]
    if gap.count("\n") <= 1 and ROW_GAP.fullmatch(gap):
        return [end + date.start(), end + date.end()]


def apply(text, data, record):
    plain = text.translate(WIDE).replace("\u3000", " ").replace("\u00a0", " ")
    if not LIFT_NAME.search(plain):
        return data
    subject = heading = route = None
    # A status exclusion bars a recommendation. It can still support a warning.
    blocked = {tuple(hit["span"]) for name in ("staff", "goods", "excluded")
               for hit in data.get(name, []) if name != "excluded" or hit.get("reason") != "status"}
    for line in re.finditer(r"[^。\n！？!?；;]+[。！？!?；;]?", plain):
        s, pos = line.group(), line.start()
        span = [pos, line.end()]
        if any(c.search(s) for c in (SWITCH, REJECT, PARTIAL, NONPUBLIC)):
            subject = heading = route = None
            continue
        if subject is not None and (pos - subject > 360 or re.search(r"\n\s*\n", plain[subject:pos])):
            heading = subject = None
        if route is not None and (pos - route > 120 or re.search(r"[。!?]|\n\s*\n", plain[route:pos])):
            route = None
        if DIRECTION.search(s):
            route = pos
        if LIFT_NAME.search(s):
            subject = pos
        if subject is None:
            continue
        bank = LIMITED_BANK.search(s)
        outage = OUTAGE.search(s) and not re.search(r"(?:停止|休止|中止)(?:しません|しない)", s)
        if outage or (bank and int(bank[1]) > int(bank[2])):
            heading = pos
        items = list(units(s, pos))
        for i, unit in enumerate(items):
            tail = s[unit.end:items[i+1].start if i+1 < len(items) else len(s)]
            if any(tuple(loc) in blocked for _, loc in unit.pairs):
                continue
            if ONLY.match(tail) and not re.search(r"停止|休止|中止|しません|できません|させない", tail):
                for key, loc in unit.pairs:
                    if not any(r["span"] == loc for r in data.get("availability", [])):
                        data.setdefault("availability", []).append(dict(id=key, span=loc, context=span))
                heading = None
                continue
            suggested = [k for k, loc in unit.pairs if k in data["model"] and
                         data.get("evidence", {}).get(k) == loc]
            if suggested and route is not None:
                guard(data, [route, line.end()], suggested)
            if suggested or re.search(r"利用可能|利用できます|使用可能|稼働中|運転中|ご利用ください|使用ください", tail):
                heading = None
                continue
            date = None
            if heading is not None and 0 <= pos-heading < 360:
                date = row_date(plain, pos + unit.end)
            if not (SUFFIX.match(tail) or date):
                continue
            for key, loc in unit.pairs:
                if not any(item["id"] == key for item in data["affected"]):
                    record(data, key, loc)
    data["condition_spans"].sort()
    return data


PROHIBITED = re.compile(
    r"(?:(?:ご?利用|使用|運転|運行)(?:禁止|不可|中止|休止|停止)|(?:休止|故障|点検|停止)中)"
    r"(?:中|となっている|されている)?(?:の)?\s*(?:(?:エレベータ[ー]?|昇降機|EV)\s*)?"
    r"[（(【「 :]*(?:第|No\.?)? *$", re.I)


def prohibit(text, data):
    """A local prohibition wins over an imperative. Keep other units and the review hold."""
    if not data["model"] or not LIFT_NAME.search(text):
        return data
    plain = text.translate(WIDE).replace("\u3000", " ")
    for line in re.finditer(r"[^。\n！？!?；;]+", plain):
        for item in units(line[0], line.start()):
            if not PROHIBITED.search(line[0][:item.start]):
                continue
            vetoed = [(k, pos) for k, pos in item.pairs if k in data["model"] and data["evidence"].get(k) == pos]
            if vetoed:
                unasserted(data, vetoed)
                span = list(line.span())
                if span not in data.setdefault("status_limits", []):
                    data["status_limits"].append(span)
    return data
