"""Read local lift roles while preserving original offsets and the printed date wording."""
from dataclasses import dataclass
import re

from access_evidence import guard
from clause_reader import WIDE
from passenger_scope import suggest, unasserted
from qualified_lifts import relax


LIFT = r"(?:エレベータ[ー]?|昇降機|(?:^|[^A-Za-z])EV(?![A-Za-z]))"
OTHER = r"(?:エスカレータ[ー]?|階段昇降機|発電機|空調機|精算機|自動改札機|券売機|洗濯機|駐車機|エアコン|タワー駐車場|電車|列車)"
TOPIC = re.compile(rf"(?P<other>{OTHER})|{LIFT}", re.I)
CODE = r"(?:[a-z]{1,3}-?)?[0-9]{1,4}[a-z]?"
PUNCT = r"(?:、|,|・|･|及び|および|並びに|または|又は|もしくは|と)"
# Require a printed unit marker. Never expand a numerical range or read a
# floor, line, exit, passenger capacity or number of cars as a unit.
GROUP = re.compile(
    rf"(?<![a-z0-9-])(?P<series>{CODE}(?: *(?:号機 *)?{PUNCT} *(?:№ *)?{CODE}){{0,9}})"
    rf" *(?:号機|号(?=エレベータ)|番(?=エレベータ))"
    rf"|(?:エレベータ[ー]?|(?<![a-z])EV) *[(]? *[Nn]o\.? *(?P<number>{CODE})(?![a-z0-9]| *[年月日時分階台基線])", re.I)
NUM = re.compile(CODE, re.I)
DASH = r"(?:[~〜–―/－-]|から|ないし|至)"
DATE = re.compile(r"(?:(?:令和|平成|昭和)?[0-9]{1,4}年 *)?[0-9]{1,2}月 *[0-9]{1,2}日"
                  r"(?:\s*(?:\([月火水木金土日](?:曜日|曜)?\)|[㈪-㈰]))?"
                  r"(?: *(?:から|[~〜–―-]) *(?:[0-9]{1,4}年 *)?(?:[0-9]{1,2}月 *)?[0-9]{1,2}日)?")
STOP = re.compile(r"(?:の|は|を|が|につきましては|については)?[、: ]*(?:終日|一時的に|一時|当面の間)?"
                  r"(?:運転|運行|稼働|使用|ご?利用|サービス)?(?:を|が|は)?(?:一時)?"
                  r"(?:停止|休止|休止中|中止|休業|中断|休転|運休|閉鎖|休止期間|使用不可|利用不可|故障中|故障のため|"
                  r"(?:ご?利用|ご?使用)?(?:が)?(?:できません|できない|いただけません|になれません))")
WORK = re.compile(r"^(?:の)?(?:更新|改修|交換|修繕|取替|入替|保守|点検)(?:工事|作業)")
HEADING = re.compile(r"(?:使用|運転|稼働|運行|利用)?(?:休止|停止|運休)(?:期間|日程|のお知らせ|時間)|"
                     r"(?:使用|ご?利用)(?:が|は)?(?:できません|いただけません)")
AVAIL = re.compile(r"(?:は|が|も|のみ)?(?:ご?利用|使用|運転)(?:が|は)?(?:可能|できます|いただけます)")
DIRECT = re.compile(r"^(?:を|に|へ|より|から)? *(?:ご?(?:利用|使用)(?:を?お願い|ください|下さい|願|なさって|"
                    r"いただ(?:き|くこと|くよう)|してくださ|し(?:て)?下さい|を?お勧め)|お(?:使い|乗り)ください|"
                    r"(?:迂回|う回|お回り|お乗り換え)(?:して|を|願|ください|$|[、。 ]))")
NARRATIVE = re.compile(r"^を(?:利用|使用)(?:する|して|し[、,])")
RIDER = re.compile(r"(?:ご?利用者|旅客|お客|来館者|来庁者|乗客|車椅子|車いす|ベビーカー|通行者)")
LIMIT = re.compile(r"利用者|お客様のうち|車椅子|車いす|ベビーカー|の方|通行者|専用|を除く|限り|のみ|以外|"
                   r"(?:階|フロア).{0,14}(?:停止しません|止まりません|通過)|(?:停電|復電)前")
NONPUBLIC = re.compile(r"貨物|荷物(?:専)?用|荷捌|運搬|搬入|搬出|厨房|スタッフ|業者|職員|従業員|作業員|業務用|関係者|工事用")
CANCEL = re.compile(r"(?:停止|休止|運休)(?:を解除|しません|しない|する予定は(?:ござい|あり)ません)|"
                    r"(?:工事|予定|点検)(?:.{0,12})?(?:中止|取り?消し|延期)|(?:中止|延期)となり|故障ではありま")
RESTORED = re.compile(r"運転再開|運行再開|復旧し|(?:完了|終了)したため.{0,15}稼働|現在.{0,12}稼働中")
UNCERTAIN = re.compile(r"延期|取り?消し|の場合|可能性|予定はあり|かもしれ|例えば|とは限|訓練|[?？]|"
                       r"停止(?:しない|しません|を解除)|休止(?:しない|しません|を解除)|(?:利用|使用)しない|"
                       r"復旧|再開|運転中|通常運転|完了|終了し(?:た|ました)|見合わせを解除|中止のお知らせ")
PARTIAL = re.compile(r"(?:階|フロア|階床).{0,12}(?:のみ|通過|不停止|止まりません|停止しません)|一部の階")


@dataclass(frozen=True)
class Units:
    start: int
    end: int
    pairs: list


def units(s, origin):
    for m in GROUP.finditer(s):
        if (re.search(rf"{DASH} *(?:第|№)? *$", s[:m.start()]) or
                re.match(rf" *{DASH} *(?:第|№)? *[a-z]?\d", s[m.end():], re.I)):
            continue
        a, b = m.span("series" if m["series"] else "number")
        pairs = [(k[0].upper(), [origin+k.start(), origin+k.end()]) for k in NUM.finditer(s, a, b)]
        if len(set(code for code, _ in pairs)) != len(pairs):
            continue
        yield Units(m.start(), m.end(), pairs)


def following(s, item, end):
    after = s[item.end:end]
    return re.sub(r"^(?:エレベータ[ー]?)?[ ]*[)〉】」〕]*[ ]*", "", after)


def apply(text, data, record):
    plain = text.translate(WIDE).replace("\u3000", " ").replace("\u00a0", " ")
    if not re.search(r"エレベータ|昇降機|(?<![a-z])EV(?![a-z])", plain, re.I):
        return data
    subject = stop_heading = -1000
    dated, closed, plans, readings, movements = {}, [], [], [], []
    protected = {tuple(hit["span"]) for name in ("staff", "goods", "excluded") for hit in data.get(name, [])}
    for line in re.finditer(r"[^。\n！？!?；;]+[。！？!?；;]?", plain):
        s, pos = line[0], line.start()
        if not s.strip():
            continue
        items = list(units(s, pos))
        topics = list(TOPIC.finditer(s))
        if HEADING.search(s) and not UNCERTAIN.search(s) and (
                (topics and not topics[-1]["other"]) or pos - subject < 200):
            stop_heading = pos
        for i, unit in enumerate(items):
            start = items[i-1].end if i else 0
            end = items[i+1].start if i+1 < len(items) else len(s)
            prefix, tail, span = s[:unit.start], following(s, unit, end), [pos, pos+len(s)]
            prior = [t for t in topics if t.start() < unit.end]
            explicit = re.match("エレベータ", s[unit.end:])
            nearest = prior[-1] if prior else None
            if (not explicit and (nearest["other"] if nearest else pos - subject > 360)):
                continue
            if not explicit and not nearest and "\n\n" in plain[subject:pos] and pos-stop_heading > 320:
                continue
            if re.match(r" *(?:の)?(?:エスカレータ|発電機|券売機)", tail):
                continue
            local = s[start:end]
            floor_limit = AVAIL.match(tail) and PARTIAL.search(tail)
            if CANCEL.search(local) and not floor_limit:
                relax(data, unit.pairs)
                continue
            if (UNCERTAIN.search(local) and not floor_limit) or s.endswith(("?", "？")):
                continue
            down = STOP.match(tail) or re.match(r"^(?:は|の)?(?:.{0,42}?階.{0,8})?[〈【]休止期間", tail)
            if down and not PARTIAL.search(tail):
                closed.extend(unit.pairs)
            elif WORK.match(tail) and not PARTIAL.search(tail):
                plans.extend(unit.pairs)
            elif pos-stop_heading <= 320:
                when = DATE.search(tail[:60])
                if when and re.match(r"^(?:は|:)? *[0-9令平成昭]", tail):
                    closed.extend(unit.pairs)
                    for key, loc in unit.pairs:
                        date = [pos + end - len(tail) + p for p in when.span()]
                        dated.setdefault(key, []).append((loc, date))
                elif re.match(r"^(?:の)?(?:作業|工事|点検)時", tail):
                    closed.extend(unit.pairs)

            if AVAIL.match(tail):
                unasserted(data, unit.pairs)
                for key, loc in unit.pairs:
                    if not any(r["span"] == loc for r in data.get("availability", [])):
                        data.setdefault("availability", []).append(dict(id=key, span=loc, context=span))
                if LIMIT.search(local) or LIMIT.search(plain[line.end():line.end()+64]):
                    guard(data, span, [k for k, _ in unit.pairs])
                continue
            if (NONPUBLIC.search(s) or PARTIAL.search(local) or
                    any(tuple(loc) in protected for _, loc in unit.pairs)):
                continue
            if DIRECT.match(tail) or (NARRATIVE.match(tail) and RIDER.search(prefix)):
                readings.extend(unit.pairs)
                if LIMIT.search(local):
                    guard(data, span, [k for k, _ in unit.pairs])
                if (i == 1 and len(items) == 2 and len(unit.pairs) == len(items[0].pairs) == 1
                        and re.search(r"迂回|う回|代替", s)):
                    movements.append((items[0].pairs[0][0], unit.pairs[0], span))
        if topics:
            subject = -1000 if topics[-1]["other"] else pos + topics[-1].end()
            if subject < 0:
                stop_heading = -1000

    # A refurbishment title alone is not evidence that passengers lose access.
    # Require explicit suspension language or a different car assigned during work.
    for k, p in plans:
        nearby = plain[max(0, p[0]-90):p[1]+320]
        if (not CANCEL.search(nearby) and (HEADING.search(nearby) or
                ("期間中" in nearby and any(abs(p[0]-loc[0]) < 320 for _, loc in readings)))
                and k not in {a for a, _ in readings}):
            closed.append((k, p))
    suggest(data, readings)
    for old, (new, use), span in movements:
        if old == new or len(dated.get(old, [])) != 1:
            continue
        loc, date = dated[old][0]
        data.setdefault("work_windows", []).append(dict(closed=old, closed_span=loc, use=new,
            use_span=use, date_spans=[date], span=span))
        guard(data, span, [new])
    for key, loc in closed:
        record(data, key, loc)
    if closed and RESTORED.search(plain):
        for line in re.finditer(r"[^。\n！？]+", plain):
            if RESTORED.search(line[0]):
                data.setdefault("status_limits", []).append(list(line.span()))
    data["condition_spans"].sort()
    data["model"].sort()
    return data
