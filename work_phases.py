"""Bind an explicit lift substitution to its own printed phase, never to today's date."""
from collections import Counter, defaultdict
from datetime import date
import re
import unicodedata

from access_evidence import guard
from japanese_works import CANCEL, DIRECT, NONPUBLIC, PARTIAL, RESTORED, TOPIC
from numbered_ranges import RANGE, TOKEN, overlaps, pair
from passenger_scope import suggest
from work_rows import WIDE

# Offsets refer to the unmodified source. Fold only single-code-point widths here.
LIFT = r"(?:エレベータ[ー]?|昇降機|(?<![A-Za-z])EV(?![A-Za-z]))"
NUMBER = r"(?:[A-Za-z]{0,2}\d{1,4}[A-Za-z]?|[①-⑳㉑-㉟㊱-㊿])"
UNIT = re.compile(rf"(?<![A-Za-z0-9-])({NUMBER}) *号機(?: *\))? *(?:{LIFT})?")
WORK = re.compile(r"^(?:の|が|は|を)?[ :、,]*(?:(?:改修|点検|更新|取替え?|交換|修繕)?"
                  r"(?:工事|作業|点検)(?:の)?(?:期間中|期間|中|時)|"
                  r"(?:(?:運転|運行|サービス|使用|ご?利用)(?:を|が|は)?)?"
                  r"(?:一時)?(?:停止|休止|運休|使用不可|利用不可|故障中|ご?利用いただけません))")
VETO = re.compile(r"見合わせ|しません|いたしません|場合|仮に|もしも|可能性|未定|未確認|"
                  r"休止しない|停止しない|取消|キャンセル|復旧|再開|解除|終了しま|完了|例示|訓練|中止|"
                  r"予定は|禁止|を除く|除外|使用しない|利用しない|専用車|予約のみ|[?？]")
ORDER = re.compile(r"順次|交互|順番に|一台ずつ|1台ずつ|1基ずつ|1機ずつ")
REPLACE = re.compile(r"取[り]?替|更新|改修|入[れ]?替|停止|交換|休止")
HEADING = re.compile(r"(?:停止|休止|運休)(?:期間|日程|日時|予定)")
YEAR = r"(?:(?:(?:令和|平成|昭和)(?:元|[0-9]{1,2})|[0-9]{4})年(?: *\([0-9]{4}年?\))? *)?"
MONTH = r"(?:1[0-2]|0?[1-9])月 *"
DAY = r"(?:3[01]|[12][0-9]|0?[1-9])日(?: *\([月火水木金土日](?:曜日|曜)?\)|[月火水木金土日]曜日)?"
TIME = r"(?: *(?:午前|午後)?[0-9]{1,2}(?:時(?:[0-9]{1,2}分)?|:[0-9]{2}))?"
DATE = re.compile(rf"(?<![0-9]){YEAR}{MONTH}{DAY}{TIME}(?: *(?:~|〜|から|至|–|－|-) *"
                  rf"(?:{YEAR}{MONTH})?{DAY}{TIME}(?:まで)?)?")
REMAINDER = re.compile(r"\d+ *(?:月|日|時|:\d\d)|(?:翌日|終日以外|を除く|毎週|平日のみ|土日祝のみ)")
BREAK = re.compile(r"\n\s*\n")
BRIDGE = re.compile(r"^(?:この間|その間|期間中|その期間中|工事期間中|休止期間中|停止期間中|代わりに|迂回先)(?:は|に)?[ :、,]*")
ROW = re.compile(r"[^。\n\r;!?]+[。;!?]?")
TABLE = re.compile(r"(?:工事|作業|点検)(?:の)?期間中[は、, ]*(?:各|対象の)?"+LIFT+
                   r"(?:は|が|を)?(?:ご?利用|使用|運転)(?:が|は)?(?:できなく|できません|不可|休止|停止)")
TABLE_UNIT = re.compile(r"^(?:[・●※] *)?("+NUMBER+r") *号機[ :]*(?:\n *)?(?="+YEAR+MONTH+DAY+r")")
SIMULTANEOUS = re.compile(LIFT+r"(?:を|が|は)?(?:全|[0-9一二三四五六七八九十]+)(?:基|機|台)同時に?(?:休止|停止|運休)")


def table_rows(plain, row, record):
    """Require a stated loss of service, a schedule and rows with their own dates."""
    for outage in TABLE.finditer(plain):
        body = plain[outage.start():outage.start()+530]
        body = re.split(r"\n\s*\n", body, maxsplit=1)[0]
        if CANCEL.search(body) or RESTORED.search(body) or any(t["other"] for t in TOPIC.finditer(body)):
            continue
        heading = re.search(r"\n[^\n]{0,20}(?:工事|作業|点検)(?:期間|日程)[ :]*\n", body)
        if not heading:
            continue
        units = []
        for line in ROW.finditer(body, heading.end()):
            if not line.start() or body[line.start()-1] != "\n":
                continue
            match = TABLE_UNIT.match(body[line.start():])
            if match:
                units.append(identifier(match, outage.start()+line.start()))
            elif UNIT.search(line[0]) or re.search(LIFT, line[0]):
                break
        if len({k for k, _ in units}) < 2:
            continue
        for key, loc in units:
            record(row, key, loc)
        joint = SIMULTANEOUS.search(body, heading.end())
        if joint:
            left = max(body.rfind("。", 0, joint.start()), body.rfind("\n", 0, joint.start()))+1
            right = body.find("。", joint.end())
            guard(row, [outage.start()+left, outage.start()+(right+1 if right >= 0 else len(body))], [])


def signature(text, windows):
    """Compare the complete multiset. The same IDs can change dates or swap roles."""
    def stamp(item):
        dates = item["date_spans"]
        if not dates:
            return ""
        printed = text[dates[0][0]:dates[-1][1]].translate(WIDE)
        return re.sub(r"\s+", "", printed).replace("〜", "~")
    return Counter((w["closed"], w["use"], stamp(w)) for w in windows)


def comparison(text, draft, source, target):
    a, b = source.get("work_windows", []), target.get("work_windows", [])
    if not (a or b):
        return None
    left, right = signature(text, a), signature(draft, b)
    return dict(changed=left != right, missing=sum((left-right).values()),
                added=sum((right-left).values()), undated=any(not k[2] for k in left.keys() | right.keys()))


DAY_LABEL = re.compile(r"(?:(\d{4})年)?(?:(\d{1,2})月)?(\d{1,2})日")


def limits(stamp):
    """Compare only complete day labels in the same calendar. Never supply a real year."""
    parts = re.split("[~至到–－-]|から", stamp.removesuffix("まで"))
    if not 1 <= len(parts) <= 2:
        return
    labels = [DAY_LABEL.fullmatch(p) for p in parts]
    if not all(labels) or not labels[0][2]:
        return
    year, month = labels[0][1], labels[0][2]
    if not year and labels[-1][1]:
        return
    try:
        # A leap-year ordinal is only a comparison key for two yearless labels.
        bounds = [date(int(m[1] or year or 2000), int(m[2] or month), int(m[3])) for m in labels]
    except ValueError:
        return
    if bounds[-1] >= bounds[0]:
        return bool(year), bounds[0], bounds[-1]


def concurrent(text, windows):
    """Return possible collisions, never an assertion of operational status."""
    dated = [(a, b, limits(s)) for a, b, s in signature(text, windows)]
    return sorted({use for _, use, x in dated for closed, _, y in dated
                   if use == closed and x and y and x[0] == y[0] and x[1] <= y[2] and y[1] <= x[2]})


def identifier(hit, origin):
    return unicodedata.normalize("NFKC", hit[1]).upper(), [origin+x for x in hit.span(1)]


def veto(s):
    return any(p.search(s) for p in (CANCEL, RESTORED, NONPUBLIC, VETO, PARTIAL)) or any(
        topic["other"] for topic in TOPIC.finditer(s))


def dates(s, pos):
    matches = list(DATE.finditer(s))
    if len(matches) > 1 or REMAINDER.search(DATE.sub("", s)):
        return None
    return [[pos+k for k in m.span()] for m in matches]


def local_role(s, unit, end):
    return WORK.match(DATE.sub("", s[unit.end():end]).lstrip(" (、,").replace("まで", "", 1))


def staggered(s, pos, row, record):
    """A range with successive work is not a single simultaneous closure."""
    for m in RANGE.finditer(s):
        clause = re.split("[、,]", s[m.end():], maxsplit=1)[0]
        if not (ORDER.search(clause) and REPLACE.search(clause) and re.search(LIFT, s)):
            continue
        ids = [pair(u, pos) for u in TOKEN.finditer(s, m.start(), m.end())]
        if len(ids) != 2 or int(ids[0][0]) >= int(ids[1][0]):
            continue
        span, context = [pos+m.start(), pos+m.end()], [pos, pos+len(s)]
        groups = row.setdefault("lift_ranges", [])
        if not any(g["span"] == span for g in groups):
            groups.append(dict(span=span, context=context, role="affected", staggered=True,
                               endpoints=[k for k, _ in ids]))
        for key, loc in ids:
            record(row, key, loc)
        guard(row, context, [])


def apply(text, row, record):
    plain = text.translate(WIDE).replace("\u3000", " ").replace("\u00a0", " ")
    if "号機" not in plain or not re.search(LIFT, plain):
        return row
    table_rows(plain, row, record)
    blocked = {tuple(i["span"]) for name in ("goods", "staff", "excluded") for i in row.get(name, [])
               if name != "excluded" or i.get("reason") != "status"}
    schedule = defaultdict(list)
    subject = heading = pending = None
    for part in ROW.finditer(plain):
        raw = part[0]
        s, pos = raw.strip(), part.start()+len(raw)-len(raw.lstrip())
        if not s:
            continue
        prior, pending = pending, None
        if subject is not None and (pos-subject > 480 or BREAK.search(plain[subject:pos])):
            subject = heading = prior = None
            schedule.clear()
        if len(s) > 400 or veto(s):
            subject = heading = None
            schedule.clear()
            continue
        if re.search(LIFT, s):
            subject = pos
        if subject is None:
            continue
        if HEADING.search(s):
            heading = pos
        staggered(s, pos, row, record)
        ranges = list(RANGE.finditer(s))
        units = [m for m in UNIT.finditer(s)
                 if not any(m.start() < r.end() and r.start() < m.end() for r in ranges)]
        if len(units) not in (1, 2):
            continue
        stop = units[1].start() if len(units) == 2 else len(s)
        a = units[0]
        key, loc = identifier(a, pos)
        when = dates(s, pos)
        if when is None or tuple(loc) in blocked:
            continue
        work = local_role(s, a, stop)
        if len(units) == 1 and not DIRECT.match(s[a.end():]) and when and (
                work or heading is not None and pos-heading < 360 and
                re.fullmatch(r"[ :]*[0-9令平成昭].*", s[a.end():])):
            schedule[key].append((loc, when))
        if len(units) == 1 and work:
            pending = key, loc, when, pos
            continue
        b = units[-1]
        trailing = s[b.end():].lstrip()
        if not DIRECT.match(trailing) or re.search(r"または|もしくは|その他|以外|しない", trailing):
            continue
        alt, dest = identifier(b, pos)
        if tuple(dest) in blocked:
            continue
        start = pos
        if len(units) == 1:
            if not prior or when or not BRIDGE.match(s) or pos-prior[3] > 170:
                continue
            key, loc, when, start = prior
        else:
            if not work or when and when[0][0] >= pos+b.start():
                continue
            if not when and len(schedule[key]) == 1:
                when = schedule[key][0][1]
            if not when and not re.search(r"期間中|工事中|作業中|点検中|停止中|休止中|工事時|作業時|点検時|迂回|代替", s):
                continue
        if not when and key in schedule and len(schedule[key]) > 1:
            guard(row, [start, pos+len(s)], [alt])
            continue
        span = [start, pos+len(s)]
        periods = row.setdefault("work_windows", [])
        if any(w["use_span"] == dest and w["closed"] == key for w in periods):
            continue
        periods.append(dict(closed=key, closed_span=loc, use=alt, use_span=dest, date_spans=when, span=span))
        suggest(row, [(alt, dest)])
        record(row, key, loc)
        guard(row, span, [alt])
    if row.get("lift_ranges"):
        row["range_conflicts"] = overlaps(row, row["model"])
    row["model"].sort()
    row["condition_spans"].sort()
    return row
