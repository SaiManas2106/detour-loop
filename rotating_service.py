"""Review staggered service limits without designating a working replacement."""
import re

from access_evidence import guard
from japanese_access import ACCESS, BARRIER, DISRUPTION, DUTY, ROUTE, SCOPE
from japanese_works import CANCEL, NONPUBLIC, PARTIAL, RESTORED, TOPIC
from work_phases import BREAK, DATE, LIFT, ROW, UNIT, WIDE, identifier

# A count is useful evidence of limited service. It is never an equipment ID.
EQUIPMENT = re.compile(LIFT)
COUNT = r"(?:[0-9]+|[一二三四五六七八九十]+)(?:台|基|機)"
SUCCESSION = re.compile(rf"交替|交代|入れ替わり|順に|順々に|順次|交互|順番|{COUNT}(?:ずつ|づつ)")
LIMITED = re.compile(rf"{COUNT}(?:のみ|だけ|しか|に制限|に減|での運転|での運用)|"
                     rf"(?:どちらか|いずれか|片方|残りの?){COUNT}|(?:利用|使用|運転|運行)(?:を|に|が)?制限")
EXCEPTION = re.compile(rf"(?:{COUNT}|全部|全て|すべて|両方|全機|全基|全台)(?:を|が|の|とも)?"
                       r"(?:一斉|同時)?(?:に|の)?(?:使用|運転|運行)?(?:を)?(?:停止|休止|運休|利用不可|使用不可)")
SEPARATE = re.compile(r" *(?:もしくは|または|又は|か|・|と|及び|および|並びに|、|,) *")
EXCLUDE = re.compile(r"取消|解除|復旧|再開|中止|延期|完了|予定は|訓練|例示|可能性|未定|"
                     r"必要はありません|制限はありません|停止しない|休止しない|できるようにな|行いません")
STAIRS = re.compile(r"階段(?:で|から|の)?(?:のみ|だけ|に限|しか)")
ASSIST = re.compile(r"(?:駅員|係員|インター?ホン|窓口|受付|防災センター|管理室).{0,30}"
                    r"(?:連絡|相談|申し出|申し付け|申付け|お知らせ|お声|呼び出)")
AFTER_HOURS = re.compile(r"(?:時間外|営業時間|開館前|閉館後|始発前|終電後|夜間|早朝|時以降|時まで)")
LABEL = re.compile(r"^[・※●■\s]*$")
WORK = re.compile(r"点検|工事|取替|交換|取り替|改修|更新|停止|運休|休止")


def mark(row, start, end):
    if any(a <= start and b >= end - 1 for a, b in row["condition_spans"]):
        return
    ids = [v for v in row["model"] if start <= row["evidence"][v][0] < end]
    guard(row, [start, end], ids)


def apply(text, row, record):
    plain = text.translate(WIDE).replace("\u3000", " ").replace("\u00a0", " ")
    if not (EQUIPMENT.search(plain) or STAIRS.search(plain)):
        return row
    subject = works = order = audience = barrier = None
    blocked = {tuple(v["span"]) for role in ("goods", "staff") for v in row.get(role, [])}
    last = 0
    for part in ROW.finditer(plain):
        s = part[0].strip()
        if not s:
            continue
        pos = part.start()+len(part[0])-len(part[0].lstrip())
        end = pos+len(s)
        if BREAK.search(plain[last:pos]) or (subject is not None and pos-subject > 440):
            subject = works = order = audience = barrier = None
        last = end
        if len(s) > 400 or any(p.search(s) for p in (CANCEL, RESTORED, EXCLUDE)):
            subject = works = order = audience = barrier = None
            continue
        if STAIRS.search(s) and (SCOPE.search(s) or BARRIER.search(s)) and not NONPUBLIC.search(s):
            mark(row, pos, end)
        if any(m["other"] for m in TOPIC.finditer(s)):
            subject = works = order = audience = barrier = None
            continue
        if EQUIPMENT.search(s):
            subject = pos
        if subject is None:
            continue
        if DISRUPTION.search(s) or BARRIER.search(s):
            works = pos
        if ACCESS.search(s):
            audience = pos
        if (ASSIST.search(s) and (audience is not None and pos-audience < 140 or AFTER_HOURS.search(s))
                and re.search(r"くださ|下さい|お願|願い|いただ|頂|申し付け", s)):
            mark(row, pos, end)
        if NONPUBLIC.search(s) or PARTIAL.search(s) or re.search(r"[?？]|場合は|の場合に", s):
            order = barrier = None
            continue
        prior, barrier = barrier, pos if BARRIER.search(s) else None
        if (prior is not None and pos-prior < 125 and EQUIPMENT.search(s)
                and "階段" in s and DUTY.search(s)):
            mark(row, prior, end)
        if ROUTE.search(s) and DUTY.search(s) and (BARRIER.search(s) or STAIRS.search(s)):
            mark(row, pos, end)
        if works is None or pos-works > 380:
            continue
        rotating = SUCCESSION.search(s)
        if rotating and WORK.search(s):
            order = pos
        if LIMITED.search(s) or EXCEPTION.search(s) or rotating and WORK.search(s):
            mark(row, pos, end)
        # Two cars printed in the same restricted rotation. No extrapolation
        # from a count, range, neighbouring project or list of usable cars.
        units = list(UNIT.finditer(s))
        if (len(units) == 2 and rotating and WORK.search(s, units[1].end())
                and SEPARATE.fullmatch(s[units[0].end():units[1].start()])
                and rotating.start() >= units[1].end()
                and not re.search(r"以外|を除|利用可能|は通常|平常|代替|ご使用ください|ご利用ください|しない|しません", s)):
            for unit in units:
                key, span = identifier(unit, pos)
                if tuple(span) not in blocked:
                    record(row, key, span)
            mark(row, pos, end)
        if (len(units) == 1 and order is not None and pos-order < 300
                and LABEL.fullmatch(s[:units[0].start()]) and WORK.search(s)
                and DATE.search(s, units[0].end()) and not DUTY.search(s)):
            key, span = identifier(units[0], pos)
            if tuple(span) not in blocked:
                record(row, key, span)
                mark(row, pos, end)
    row["condition_spans"].sort()
    return row
