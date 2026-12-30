"""Read printed Japanese lift ranges and circled unit labels without expanding intervals."""
import re
import unicodedata

from access_evidence import guard
from japanese_works import CANCEL, DIRECT, LIMIT, NONPUBLIC, PARTIAL, RESTORED, TOPIC
from partial_service import EXCEPTION
from passenger_scope import suggest
from qualified_lifts import unasserted
from work_rows import LIFT_NAME, WIDE

# Each of these glyphs occupies one code point. Convert a *captured ID* only,
# because applying NFKC to an entire sentence can shift every later span.
CIRCLED = r"[①-⑳㉑-㉟㊱-㊿]"
NUMBER = rf"(?:[0-9]{{1,4}}|{CIRCLED})"
LEFT = rf"(?<![A-Za-z0-9{CIRCLED[1:-1]}])"
TOKEN = re.compile(NUMBER)
RANGE = re.compile(LEFT + rf"(?P<lo>{NUMBER}) *(?:号機 *)?(?:[~〜–―−-]|から) *"
                   rf"(?P<hi>{NUMBER}) *号機(?: *まで)?")
SERIES = re.compile(LEFT + rf"{NUMBER}(?: *(?:号機 *)?(?:、|・|,|及び|および|と) *{NUMBER}){{0,15}} *号機")
CIRCLE = re.compile(CIRCLED)
INVALID = re.compile(r"訓練|例示|可能性|未定|延期|取り?消|を除|以外|対象外|中止|復旧|再開|解除|"
                     r"しません|しない|いたしません|未確認|見合わせ|場合|かもしれ|ではありません|"
                     r"できる場合|利用しない|利用しな|利用にならない|ご遠慮|禁止|一部の階|不停止|[?？]")
DOWN = re.compile(r"^(?:は|が|の|を)? *(?:一時|終日|当面)? *(?:(?:サービス|運行|運転|稼働|ご?利用|使用)"
                  r"(?:を|が|は)? *)?(?:一時|終日|完全に)?(?:停止|休止|運休|故障|使用不可|利用不可|"
                  r"ご?利用(?:は|が)?(?:できません|いただけません))"
                  r"(?=中|期間|時間|日時|日程|予定|とな|します|いたし|させ|する|により|のため|です|[。、, ]|$)")
UP = re.compile(r"^(?:は|が|のみ|だけ|も)? *(?:通常)?(?:稼働|運転|運行|可動|使用可能|利用可能)"
                r"(?=中|します|して|いたし|とな|です|[。、, ]|$)")
ACTION = re.compile(r"^(?:を|に|へ)? *(?:ご?(?:利用|使用)(?:ください|下さい|願います|をお願いします|"
                    r"いただき|頂き|いただくよう)|お使いください|お乗りください)")
SCOPE = re.compile(r"(?:停止|運休|休止)(?:期間|時間|対象|する(?:号機|エレベータ))|対象号機")
RUNNING = re.compile(r"一部(?:の|のみ|だけ)?(?:で)?(?:稼働|運転|運行)|"
                     r"(?:運転|運行|稼働)(?:中|する|している)(?:の|号機|エレベータ)|"
                     r"(?:利用可能|使用可能)(?:な|の)(?:号機|エレベータ)")
HEADER = re.compile(r"^(?:※|■|・|●|○|【|[ (])*?(?:(?:乗用|対象)?(?:エレベータ[ー]?|昇降機))?"
                    r" *(?:対象号機|停止対象|休止対象|停止号機|休止号機)? *[:(「【 ]*$")
AREA = re.compile(r"[ (、,:・/=一-龯]{0,20}")
NEW_TOPIC = re.compile(r"エスカレータ|発電機|空調機|自動販売機|券売機|駐車機|改札機|電車|列車")
RANGE_TAIL = re.compile(r"^(?:[~〜–―−-]|から) *[0-9①-⑳㉑-㉟㊱-㊿]")
NOUN = re.compile(r"^(?:エレベータ[ー]?|昇降機) *")
OBLIGATION = re.compile(r"^(?:を)?ご?(?:利用|使用)いただくことに(?:なり|なっ|なる)")
ACCESS = re.compile(r"^(?:は|につきましては|に関しましては|については)?[、, ]*"
                    r"(?:地下)?[0-9]{1,3}階(?:から|より|まで)の?ご?(?:利用|使用)(?:も|が|は)?"
                    r"可能(?=です|でござい|となります|[。 ]|$)")
LIMITED = re.compile(r"階(?:行き|から|より|まで)|患者|ご?家族|来館者|車椅子|車いす|専用|の方")


def pair(match, pos):
    return unicodedata.normalize("NFKC", match[0]), [pos+match.start(), pos+match.end()]


def contexts(plain, *, extended=False):
    """Use a short lift topic and at most one adjacent operating list."""
    subject = heading = None
    for part in re.finditer(r"[^。\n\r!?;]+[。!?;]?", plain):
        s, pos = part[0], part.start()
        if not s.strip():
            continue
        if subject is not None and (pos-subject > 220 or re.search(r"\n\s*\n", plain[subject:pos])):
            subject = heading = None
        topics = list(TOPIC.finditer(s))
        if extended and topics and topics[0]["other"] and not topics[-1]["other"]:
            # A passenger can take an escalator, then a group of lifts. Require
            # an explicit new noun after a clause boundary and keep its offsets.
            boundary = max(s.rfind(ch, 0, topics[-1].start()) for ch in ("、", ","))
            if boundary > topics[0].end() and RANGE.search(s[boundary+1:]):
                s, pos = s[boundary+1:], pos+boundary+1
                topics = list(TOPIC.finditer(s))
        if topics and not topics[0]["other"]:
            subject, heading = pos, None
        if subject is None:
            continue
        if s.endswith("?"):
            subject = heading = None
            continue
        yield s, pos, heading
        heading = None
        if (topics and topics[-1]["other"] or NONPUBLIC.search(s) or INVALID.search(s)
                or NEW_TOPIC.search(s) or EXCEPTION.search(s)):
            subject = None
        elif RUNNING.search(s):
            heading = ("available", pos)
        elif SCOPE.search(s):
            heading = ("affected", pos)


def evidence(s, a, end, stop, heading, extended=False):
    left = s[:a]
    nearby = left.rsplit("、", 1)[-1].rsplit(",", 1)[-1]
    topics = list(TOPIC.finditer(left))
    if (topics and topics[-1]["other"] or NONPUBLIC.search(nearby)
            or re.search(r"(?:第?[0-9]+階|ホーム|出口|のりば|番線|定員|点検項目) *$", nearby)):
        return
    tail = s[end:stop].lstrip(" )」】")
    local = re.split(r"、|,|エスカレータ|発電機|自動販売機", tail, maxsplit=1)[0]
    if (RANGE_TAIL.match(tail) or re.search(r"[~〜–―−-] *$", left)
            or any(t.search(nearby+local) for t in (INVALID, CANCEL, RESTORED, PARTIAL, EXCEPTION, NONPUBLIC))):
        return
    if DOWN.match(tail):
        return "affected"
    if UP.match(tail):
        return "available"
    if ACTION.match(tail) and DIRECT.match(tail.replace("頂き", "いただき")):
        return "use"
    if extended and not re.search(r"取消|変更前|予定は|なりません|ございません|利用不可|禁止|しないで|[?？]", s):
        instruction = NOUN.sub("", tail).replace("頂", "いただ")
        if ACTION.match(instruction) or OBLIGATION.match(instruction):
            return "use"
        if ACCESS.match(instruction):
            return "available"
    if not tail.strip(" 。,、)】") or (stop < len(s) and not local.strip() and AREA.fullmatch(tail)):
        if (SCOPE.search(nearby) and re.search(r"(?:対象号機|停止対象|休止対象) *[:( ]*$", nearby)
                or heading and heading[0] == "affected" and HEADER.fullmatch(left)):
            return "affected"
        if heading and heading[0] == "available" and AREA.fullmatch(nearby) and not re.search(r"無効|休止|停止|故障|運休|禁止|対象外", nearby):
            return "available"


def apply(text, data, record, *, extended=False):
    plain = text.translate(WIDE).replace("\u3000", " ").replace("\u00a0", " ")
    if "号機" not in plain or not LIFT_NAME.search(plain) or not (CIRCLE.search(plain) or RANGE.search(plain)):
        return data
    blocked = {tuple(hit["span"]) for name in ("staff", "goods", "excluded") for hit in data.get(name, [])
               if name != "excluded" or hit.get("reason") != "status"}
    for s, pos, heading in contexts(plain, extended=extended):
        ranges = list(RANGE.finditer(s))
        items = ranges + [m for m in SERIES.finditer(s) if not any(r.start() < m.end() and m.start() < r.end() for r in ranges)]
        items.sort(key=lambda m: m.start())
        for i, item in enumerate(items):
            interval = item.re is RANGE
            if not interval and not CIRCLE.search(item[0]):
                continue
            stop = items[i+1].start() if i+1 < len(items) else len(s)
            ids = [pair(m, pos) for m in TOKEN.finditer(s, item.start(), item.end())]
            if any(tuple(loc) in blocked for _, loc in ids) or len({k for k, _ in ids}) != len(ids):
                continue
            if interval and (len(ids) != 2 or int(ids[0][0]) >= int(ids[1][0])):
                continue
            role = evidence(s, item.start(), item.end(), stop, heading, extended)
            if not role:
                continue
            span = [pos+item.start(), pos+item.end()]
            context = [heading[1] if heading else pos, pos+len(s)]
            if interval:
                data.setdefault("lift_ranges", []).append(dict(span=span, context=context, role=role,
                    endpoints=[k for k, _ in ids]))
            if role == "use":
                if interval:
                    # Do not let an interval look like two individual instructions.
                    unasserted(data, ids)
                    if extended and LIMITED.search(s):
                        guard(data, context, [])
                else:
                    suggest(data, ids)
                    if LIMIT.search(s):
                        guard(data, context, [k for k, _ in ids])
            elif role == "available":
                for key, loc in ids:
                    if not any(q["span"] == loc for q in data.get("availability", [])):
                        data.setdefault("availability", []).append(dict(id=key, span=loc, context=context))
            else:
                for key, loc in ids:
                    record(data, key, loc)
    if data.get("lift_ranges"):
        data["range_conflicts"] = overlaps(data, data["model"])
    data["condition_spans"].sort()
    return data


def overlaps(source, ids):
    """Check a proposed number without asserting that intervening units exist."""
    return sorted({key for key in ids if re.fullmatch(r"[0-9]{1,5}", key)
                   for g in source.get("lift_ranges", []) if g["role"] == "affected"
                   and int(g["endpoints"][0]) < int(key) < int(g["endpoints"][1])})
