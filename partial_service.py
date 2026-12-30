"""Read the scope of Japanese multi-car work and distinguish service from directions."""
import re

from access_evidence import guard
from japanese_works import NONPUBLIC, units
from work_rows import LIFT_NAME, REJECT, SWITCH, WIDE

# A count belongs to a printed list only if it agrees with its cardinality.
COUNT = r"(?P<count>[0-9]{1,2}) *(?:機|台|基)"
SERVICE = r"(?:運用|運行|運転|稼働)"
OPERATING = re.compile(
    r"^[ )】」]*(?:の|は|が|を)? *" + COUNT + r" *(?:のみ|だけ)?(?:での|で|の|が|を)? *" + SERVICE +
    r"(?=と(?:な|し)|し(?:て|ます)|中|です|[。、 ]|$)")
REDUCED = re.compile(
    r"^[ )】」]*(?:の|は|を)?(?:改修|点検|更新|取替|交換|修繕)?(?:工事|作業|点検)"
    r"(?:期間)?中(?:は|の間は|に|、|,| )*"
    r"(?:(?:館内|構内|乗用|当該|対象)?(?:エレベータ[ー]?|昇降機)(?:のうち|は|が|を)?)?"
    r" *(?:[0-9]+ *(?:機|台|基)(?:のうち|中))? *" + COUNT + r" *(?:のみ|だけ)(?:での|で|の|が|を)? *"
    + SERVICE + r"(?=と(?:な|し)|し(?:て|ます)|中|です|[。、 ]|$)")
ROTATES = re.compile(r"(?:もう一方|もう片方|他方).{0,20}(?:稼働|運転|運行|利用可能)|"
                     r"(?:順次|交互|1(?:機|台|基)ずつ|順番に).{0,12}(?:改修|点検|更新|工事|停止|休止|運転)")
EXCEPTION = re.compile(r"中止を予定|(?:工事|運転|運行|稼働)(?:は|を|の)?(?:未定|しない|しません|中止予定|見合わ)"
                       r"|試運転|仮定|例示|訓練|調整中|との報告|見通し|検討|行いません|行わない")
PASSENGER = re.compile(r"(?:車いす|車椅子|歩行.{0,8}困難|ベビーカー|移動に.{0,6}不自由|松葉杖|お体の不自由)")
LIMIT = re.compile(r"(?:優先|乗車でき|ご?利用でき|ご?利用いただけ|観覧ができ|介助|誘導|ご遠慮|お断り|専用|限られ)")
FLOOR = re.compile(r"[0-9]+階(?:以上|以下|より|から|まで)?[^。\n]{0,28}(?:お越し|向かう|ご利用|移動|行く|へのアクセス)")
TIME_OR_STAIRS = re.compile(r"(?:時間|お時間)に余裕を|階段(?:で|の)?(?:のみ|だけ)|階段をご利用|"
                            r"階段以外.{0,9}(?:ありません|ございません)|移動できません|行くことができません")


def rotation(plain, sentence, ids):
    """Only accept a later statement under a matching unit list, within this section."""
    if ROTATES.search(sentence[0]):
        return list(sentence.span())
    start = sentence.end()
    nearby = re.split(r"\n\s*\n", plain[start:start+280], maxsplit=1)[0]
    heading = None
    for line in re.finditer(r"[^。\n]+", nearby):
        s = line[0]
        if any(p.search(s) for p in (REJECT, SWITCH, EXCEPTION)) or re.search(r"しません|しない|できません|[?？]", s):
            break
        other = {k for g in units(s, 0) for k, _ in g.pairs}
        if other == set(ids):
            heading = start + line.start()
        elif other:
            heading = None
        if heading is not None and ROTATES.search(s) and (other or LIFT_NAME.search(s)):
            return [heading, start + line.end()]
        if not other:
            heading = None
    return None


def apply(text, data, record):
    plain = text.translate(WIDE).replace("\u3000", " ").replace("\u00a0", " ")
    if not LIFT_NAME.search(plain):
        return data
    subject = None
    blocked = {tuple(hit["span"]) for name in ("staff", "goods", "excluded")
               for hit in data.get(name, []) if name != "excluded" or hit.get("reason") != "status"}
    for m in re.finditer(r"[^。\n！？!?；;]+[。！？!?；;]?", plain):
        s, pos = m[0], m.start()
        if not s.strip():
            continue
        if SWITCH.search(s) or EXCEPTION.search(s) or s.endswith(("?", "？")):
            subject = None
            continue
        if LIFT_NAME.search(s):
            subject = pos
        if subject is None or pos - subject > 240 or re.search(r"\n\s*\n", plain[subject:pos]):
            continue
        # A condition on a visitor's destination deserves review, but cannot
        # substantiate an equipment outage.
        if REJECT.search(s):
            if not REJECT.search(s.replace("の場合", "")) and FLOOR.search(s) and TIME_OR_STAIRS.search(s):
                guard(data, list(m.span()), [])
            subject = None
            continue
        span = list(m.span())
        # Staff guiding passengers are different from staff-only cars.
        if (PASSENGER.search(s) and LIMIT.search(s) and not re.search(r"(?:職員|業者|スタッフ)専用", s)
                or FLOOR.search(s) and TIME_OR_STAIRS.search(s)):
            guard(data, span, [])
        if NONPUBLIC.search(s):
            subject = None
            continue
        groups = list(units(s, pos))
        for i, group in enumerate(groups):
            n = len(group.pairs)
            if n < 2 or any(tuple(loc) in blocked for _, loc in group.pairs):
                continue
            end = groups[i+1].start if i+1 < len(groups) else len(s)
            tail = s[group.end:end]
            ids = [k for k, _ in group.pairs]
            operating = OPERATING.match(tail)
            if operating and int(operating["count"]) == n:
                for key, loc in group.pairs:
                    if not any(r["span"] == loc for r in data.get("availability", [])):
                        data.setdefault("availability", []).append(dict(id=key, span=loc, context=span))
                continue
            reduced = REDUCED.match(tail)
            if not reduced or not 0 < int(reduced["count"]) < n:
                continue
            # The group alone does not say which unit closes. Require a separate
            # indication of alternating service before linking individual warnings.
            confirm = rotation(plain, m, ids)
            if span not in data.setdefault("status_limits", []):
                data["status_limits"].append(span)
            data.setdefault("partial_service", []).append(dict(ids=ids, running=int(reduced["count"]),
                 span=span, rotating=bool(confirm), rotation_span=confirm))
            if confirm:
                for key, loc in group.pairs:
                    if not any(item["id"] == key for item in data["affected"]):
                        record(data, key, loc)
    data["condition_spans"].sort()
    return data
