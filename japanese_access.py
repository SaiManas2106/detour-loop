"""Locate Japanese passenger conditions without inferring any lift identifiers."""
import re

from access_evidence import guard
from japanese_works import CANCEL, NONPUBLIC, RESTORED, TOPIC
from work_phases import LIFT, ROW, WIDE

ACCESS = re.compile(r"(?:お越し|来場|来館|利用|乗車|降車|通行|入場|到着|利用予定|乗換え?|乗り換え)"
                    r"(?:を|の|な|する|される|いただく|いただく予定の|ご希望の|にて)?(?:の)?(?:方|お客|皆様|みなさま)|"
                    r"車いす|車椅子|ベビーカー|お身体の不自由|歩行困難|身障者|乗客|患者")
DUTY = re.compile(r"(?:ご?(?:利用|使用)|通行|お使い|お回り|お乗り|迂回|お進み|ご連絡|お知らせ|お申し出|お越し)"
                  r"(?:に|を|して|し|いただくよう|くださいま(?:す|し)よう|なさって|頂くよう)?"
                  r"(?:ください|下さい|願います|お願い|いただく|頂く|いただき|頂き|くださいま[すし]よう)")
ROUTE = re.compile(rf"{LIFT}|階段|通路|スロープ|迂回路|出入口|玄関|改札|歩道橋|入口|出口|係員|駅員")
SCOPE = re.compile(r"期間中|工事中|点検中|停止中|休止中|運休中|工事の間|時間帯|休止期間|停止期間")
BARRIER = re.compile(r"(?:通行|使用|ご?利用|出入[り]?|移動|上り下り)(?:すること)?(?:は|の|が)?"
                     r"(?:できない|出来ない|できません|出来ません|いただけません|になれません|不可)")
LIMIT = re.compile(r"のみ|限[りら]|専用|以外|だけ|からしか|に限って")
DISRUPTION = re.compile(r"運転停止|更新工事|改修工事|リニューアル|停止|休止|運休|点検|工事|故障|使用制限|"
                        r"稼働台数|使用可能な.{0,15}減少|通行止め")
LOCATION = re.compile(r"(?:北|南|東|西|反対|向かい|別館|本館|外来棟|隣接|向い|別の|ほかの|他の|隣の)"
                      r"(?:側|口|棟|隣|付近|通路)?(?:の)?(?:エレベータ|昇降機|階段|出入口|通路)")
NEG = re.compile(r"必要(?:は|が)?ありません|不要です|取消|中止|復旧|再開|しないで|禁止|しなくて|"
                 r"利用を控え|使わず|不要となり|例示|訓練|予定はありません|[?？]")
ARRIVAL = re.compile(r"(?:電車|列車)(?:で|にて|をご利用の|での)(?=お越し|来館|来場|方)")
CONTACT = re.compile(r"係員|駅員|窓口|職員|スタッフ|改札口")
REQUEST = re.compile(r"お申し出|お知らせ|お声[掛が]け|声をおかけ|ご連絡|ご相談")


def apply(text, row):
    plain = text.translate(WIDE).replace("\u3000", " ").replace("\u00a0", " ")
    if not re.search(LIFT, plain):
        return row
    subject = works = lead = None
    for part in ROW.finditer(plain):
        raw = part[0]
        s = raw.strip()
        if not s:
            continue
        pos = part.start()+len(raw)-len(raw.lstrip())
        previous, lead = lead, None
        if subject is not None and (pos-subject > 300 or re.search(r"\n\s*\n", plain[subject:pos])):
            subject = works = previous = None
        if (len(s) > 370 or NEG.search(s) or CANCEL.search(s) or RESTORED.search(s)
                or any(t["other"] and not ARRIVAL.match(s, t.start()) for t in TOPIC.finditer(s))):
            subject = works = None
            continue
        lift = re.search(LIFT, s)
        if lift:
            subject = pos
        if DISRUPTION.search(s) and lift:
            works = pos
        if works is not None and pos-works > 300:
            works = None
        audience = ACCESS.search(s)
        if audience and not NONPUBLIC.search(s) and s.endswith(("は", "には", "へ", "、", ":", "の方", "方へ")):
            lead = pos
        if subject is None or not ROUTE.search(s):
            continue
        if NONPUBLIC.search(s) and not (audience and REQUEST.search(s) and CONTACT.search(s)):
            continue
        if previous is not None and (pos-previous > 95 or re.search(r"\n\s*\n", plain[previous:pos])):
            previous = None
        if not (DUTY.search(s) or (CONTACT.search(s) and REQUEST.search(s) and "ください" in s)):
            continue
        # A nearby project title does not make an inventory list a directive.
        # A clearly named opposite lift after an inspection is an ordinary
        # direction. A location alone needs checking against the site record.
        unresolved = LOCATION.search(s) and not re.search(r"号機|(?:No\.?|番号) *[A-Za-z0-9]", s)
        if not (audience or previous is not None or BARRIER.search(s) or
                (works is not None and (unresolved or SCOPE.search(s) and LIMIT.search(s))) or
                (lift and LIMIT.search(s) and "階" in s)):
            continue
        context = [previous if previous is not None else pos, pos+len(s)]
        ids = [k for k in row["model"] if context[0] <= row["evidence"][k][0] < context[1]]
        if not any(a <= context[0] and b >= context[1]-1 for a, b in row["condition_spans"]):
            guard(row, context, ids)
    row["condition_spans"].sort()
    return row
