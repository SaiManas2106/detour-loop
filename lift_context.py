"""Disambiguate Japanese shutdown schedules and material handling from rider directions."""
import re

from access_evidence import guard
from japanese_works import CANCEL, DATE, NONPUBLIC, PARTIAL, RESTORED, TOPIC
from numbered_ranges import INVALID, LEFT, NUMBER, RANGE, TOKEN, pair
from qualified_lifts import unasserted
from work_rows import LIFT_NAME, WIDE

UNIT = rf"{NUMBER} *号機"
CODE = re.compile(LEFT + UNIT)
LIFT = r"(?:エレベータ[ー]?|昇降機)"
SHORT = re.compile(LEFT + rf"(?:{NUMBER} *号 *(?:・|、|,|及び|と) *){{0,15}}"
                   rf"{NUMBER} *号 *{LIFT}(?:の)?(?:運転|運行)?(?:停止|休止|運休)期(?:間|日)")
DATE_ROW = re.compile(rf"{LIFT} *\( *({UNIT}) *\) *[: ]*")
PARALLEL_YEAR = re.compile(r"(?:令和|平成|昭和)[0-9]{1,2}年? *\( *([0-9]{4})年? *\)年?")
SCHEDULE = re.compile(r"(?:改修|点検|更新|取替|交換|修繕)(?:工事|作業)?(?:の)?(?:期間|日程|予定表)")
ROTATION = re.compile(r"(?:1|一)(?:機|台|基)(?:毎|ずつ|ごとに)(?:順次)?(?:運転を)?(?:停止|休止|運休)")
SERVICE = re.compile(r"(?:機材|資材|荷物|商品|搬入物|備品|貨物)(?:等)?の(?:搬入|搬出|運搬)|"
                     r"^(?:【|■|・|●|※)?(?:搬出入|搬入出|荷捌き|搬入・搬出)(?:時|について|の際|】)")
PASSENGER = re.compile(r"乗客|旅客|お客|来館者|来場者|患者|一般の|利用者|車椅子|車いす|ベビーカー")
EXCLUDE = re.compile(r"(?:入場|来場|納品)者以外|も含む|に限らず|兼用|共用|以外|を除く|ただし|なお|但し")
CARGO = re.compile(r"(?:搬出入|搬入|搬出|荷物|貨物|運搬)用")
GUIDED = re.compile(r"(?:係員|案内員|誘導員|スタッフ|職員).{0,80}(?:指示|案内|誘導)に(?:従|したが)")
STAIRS = re.compile(r"(?:必ず)?階段(?:を|で)(?:ご?利用|お使い|移動)(?:して)?(?:ください|下さい|願います)")
BARRIER = re.compile(r"(?:停止|休止|運休).{0,48}エレベータ[ー]?.{0,26}(?:できません|できない|不可|いただけません)")
DEDICATED = re.compile(r"^(?:は|が|の)?(?:ご?使用|ご?利用)(?:が|は)?できなくなり")
ACTION = re.compile(r"(?:ご?利用|使用|お使い)(?:して)?(?:ください|下さい|願います|をお願い)")
SEPARATOR = re.compile(r"[^\n。!?;]+[。!?;]?")


def pieces(plain):
    for line in SEPARATOR.finditer(plain):
        value = line[0].strip()
        if value:
            yield value, line.start() + len(line[0]) - len(line[0].lstrip())


def goods(row, ids):
    unasserted(row, ids)
    for key, span in ids:
        if not any(item["span"] == span for item in row["goods"]):
            row["goods"].append(dict(id=key, span=span))


def apply(text, row, record):
    plain = text.translate(WIDE).replace("\u3000", " ").replace("\u00a0", " ")
    if not LIFT_NAME.search(plain):
        return row
    cargo = barrier = schedule = rotation = subject = None
    for s, pos in pieces(plain):
        if INVALID.search(s) and not (LIFT_NAME.search(s) or CODE.search(s) or CANCEL.search(s)
                                      or SCHEDULE.search(s) or RESTORED.search(s)):
            if re.search(r"中止|取り?消|延期|解除|復旧", s):
                rotation = None
            cargo = barrier = schedule = subject = None
            continue
        if len(s) > 400 or any(p.search(s) for p in (CANCEL, RESTORED, PARTIAL, INVALID, EXCLUDE)):
            cargo = barrier = schedule = rotation = subject = None
            continue
        if any(m["other"] for m in TOPIC.finditer(s)):
            cargo = barrier = schedule = rotation = subject = None
            continue
        lift = LIFT_NAME.search(s)
        if rotation is not None and re.search(r"\n\s*\n", plain[rotation:pos]):
            rotation = schedule = None
        if ROTATION.search(s) and (lift or subject is not None and pos-subject <= 180
                                   and not re.search(r"\n\s*\n", plain[subject:pos])):
            rotation = pos
        subject = pos if lift else None
        if SCHEDULE.search(s) and rotation is not None and pos-rotation < 450:
            schedule = pos
        if schedule is not None and (pos-schedule > 480 or "\n\n" in plain[schedule:pos]):
            schedule = None
        if cargo is not None and (not lift or pos-cargo > 180 or re.search(r"\n\s*\n", plain[cargo:pos])
                                  or PASSENGER.search(s)):
            cargo = None
        if not PASSENGER.search(s) and SERVICE.search(s):
            cargo = pos
        if barrier is not None:
            if pos-barrier < 160 and STAIRS.search(s) and "\n\n" not in plain[barrier:pos]:
                guard(row, [barrier, pos+len(s)], [])
            barrier = None
        if BARRIER.search(s):
            barrier = pos
        if not lift:
            continue
        for match in SHORT.finditer(s):
            if not NONPUBLIC.search(s[:match.start()]) and not re.search(r"出口|入口|線|番線|室|棟|階|乗り場", s[:match.start()]):
                for token in TOKEN.finditer(s, match.start(), match.end()):
                    record(row, *pair(token, pos))
        if GUIDED.search(s) and CARGO.search(s) and ACTION.search(s):
            guard(row, [pos, pos+len(s)], [])
        ids = [pair(TOKEN.match(s, u.start()), pos) for u in CODE.finditer(s)]
        if cargo is not None:
            if ids and not RANGE.search(s) and not PASSENGER.search(s) and not re.search(r"専用では|利用禁止|利用しない", s):
                goods(row, ids)
            cargo = None
        if schedule is not None:
            for m in DATE_ROW.finditer(s):
                dates = PARALLEL_YEAR.sub(r"\1年", s[m.end():])
                if DATE.match(dates) and not ACTION.search(s):
                    key, span = pair(TOKEN.match(s, m.start(1)), pos)
                    unasserted(row, [(key, span)])
                    record(row, key, span)
        if rotation is not None and pos-rotation < 450 and not ACTION.search(s):
            # A parenthesised equipment list is not a request to board.
            if re.search(rf"{LIFT} *\( *{UNIT}", s) and not re.search(r"乗車|お乗り|迂回|お願い|お回り|ご利用|お使い", s):
                unasserted(row, ids)
        for u in CODE.finditer(s):
            if PASSENGER.search(s) and DEDICATED.match(s[u.end():]) and not ACTION.search(s):
                unit = pair(TOKEN.match(s, u.start()), pos)
                unasserted(row, [unit])
                record(row, *unit)
    row["condition_spans"].sort()
    return row
