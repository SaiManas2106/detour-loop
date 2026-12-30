"""Link shutdown headings to bounded, explicitly labelled Japanese lift lists."""
import re

from access_evidence import guard
from japanese_works import CODE, NONPUBLIC, PARTIAL, UNCERTAIN, units
from partial_service import EXCEPTION
from work_rows import LIFT_NAME, REJECT, SWITCH, WIDE

# A target heading alone is common in inventories. Require shutdown evidence too.
STOP = re.compile(r"(?:停止|休止|運休)(?:日時|日程|期間|時間|対象|する(?:機器|号機)|のお知らせ)|"
                  r"(?:運転|運行|利用|使用)(?:を|が|は)?(?:停止|休止|できません)")
TARGET = re.compile(r"^(?:[・■※◎◆●# ]*|\([0-9]+\) *)(?:(?:運転|運行|使用|利用)?(?:休止|停止|運休))?"
                    r"対象(?:となる|の)?(?:エレベータ[ー]?|昇降機|号機|機器|設備) *[:：]? *", re.I)
END = re.compile(r"営業再開|運転予定|稼働|利用可能|使用可能|対象外|通常通り|変更なし|予定なし|"
                 r"対象では|除外|使用できる|影響なし|停止なし|(?:停止|休止)いたしません|取りやめ|[?？]")
# In a collapsed table, a set of unit numbers followed by one undivided
# calendar is ambiguous. Require a period for each member and an explicit
# statement that the respective unit cannot run during its works.
WINDOW = re.compile(r"\d{1,2}月(?:[上中下]旬|\d{1,2}日) *[~〜～\-－―–] *"
                    r"(?:\d{1,2}月)?(?:[上中下]旬|\d{1,2}日)")
PER_UNIT = re.compile(r"(?:当該|該当|対象|各)(?:の)?(?:エレベータ[ー]?|号機|昇降機)(?:の運転)?(?:は|を|が)"
                      r"[^。\n]{0,32}(?:運転|運行|使用|利用)(?:が|は)?(?:できません|不可)")
EACH = re.compile(rf"(?P<key>{CODE}) *号機", re.I)
GUIDED = re.compile(r"(?:停止|休止|運休)(?:時間|期間)?(?:中|内|時)(?:は|に|には|、|,).{0,55}"
                    r"(?:階段|エレベータ[ー]?).{0,20}(?:ご案内|誘導)(?:いたし|し|させて)")


def blocked(s):
    return any(p.search(s) for p in (SWITCH, REJECT, NONPUBLIC, PARTIAL, UNCERTAIN, EXCEPTION, END))


def listed(line, origin):
    """Reject prose, unmarked numbers, partial matches, floors and ranges."""
    pairs, last = [], 0
    for group in units(line, origin):
        if line[last:group.start].strip(" \t・、,●■") or not line[group.start:group.end].endswith("号機"):
            return []
        pairs.extend(group.pairs)
        last = group.end
    if line[last:].strip(" \t。、,") or len({k for k, _ in pairs}) != len(pairs):
        return []
    return pairs


def columns(s, start, following):
    labels, sep, calendar = s.partition("|")
    if not sep or not PER_UNIT.search(following) or blocked(following):
        return []
    matches = list(EACH.finditer(labels))
    # Accept only dated windows with optional short parenthetical notes.
    periods = re.split(r"---|・", calendar, maxsplit=1)[0]
    periods = re.sub(r"\([^()\n]{1,28}\)", "", periods)
    periods = re.sub(r"(?:(?:昭和|平成|令和)?(?:[0-9]{1,4}|元) *年)", "", periods)
    if (len(matches) < 2 or EACH.sub("", labels).strip(" 、,・") or EACH.search(calendar)
            or len({v["key"].upper() for v in matches}) != len(matches)
            or len(WINDOW.findall(periods)) != len(matches) or WINDOW.sub("", periods).strip(" 、,")):
        return []
    return [(v["key"].upper(), [start+v.start("key"), start+v.end("key")]) for v in matches]


def apply(text, data, record):
    plain = text.translate(WIDE).replace("\u3000", " ").replace("\u00a0", " ")
    if not LIFT_NAME.search(plain):
        return data
    veto = {tuple(hit["span"]) for name in ("staff", "goods", "excluded") for hit in data.get(name, [])
            if name != "excluded" or hit.get("reason") != "status"}
    seen = {v["id"] for v in data["affected"]}
    subject = stop = target = None
    lines = list(re.finditer(r"[^\n\r]+", plain))
    for i, line in enumerate(lines):
        s, pos = line[0].strip(), line.start() + len(line[0]) - len(line[0].lstrip())
        if not s:
            continue
        if subject is not None and (pos - subject > 580 or re.search(r"\n\s*\n", plain[subject:pos])):
            subject = stop = target = None
        if LIFT_NAME.search(s) and not PER_UNIT.search(s):
            if subject is None or not TARGET.match(s):
                stop = target = None
            subject = pos
        if subject is None:
            continue
        if (GUIDED.search(s) and not re.search(r"専用|誘導しない|いたしません|中止|仮に", s)
                and not any(p.search(s) for p in (SWITCH, REJECT, UNCERTAIN, EXCEPTION))):
            guard(data, [pos, pos+len(s)], [])
        if blocked(s):
            subject = stop = target = None
            continue
        if STOP.search(s):
            stop, target = pos, None
        if stop is not None and pos-stop > 320:
            stop = target = None
        tail = plain[line.end():line.end()+160]
        nextline = tail.lstrip(" \t\r\n").split("\n", 1)[0]
        if re.match(r"\r?\n[ \t]*\r?\n", tail):
            nextline = ""
        pairs = []
        if "|" in s and stop is not None:
            pairs = columns(s, pos, nextline)
            target = None
        elif stop is not None:
            if title := TARGET.match(s):
                target = pos
                pos += title.end()
                s = s[title.end():]
                if not s:
                    continue
            if target is not None and pos-target <= 240:
                pairs = listed(s, pos)
                if not pairs:
                    target = None
        if not pairs or any(tuple(loc) in veto for _, loc in pairs):
            continue
        if (re.search(r"^(?:は|を|の|※|ただし|なお|今回|上記|この|本件)", nextline) and blocked(nextline)
                or re.search(r"(?:中止|延期|取消|取り消し|復旧|対象外|停止しませ|停止しない)", nextline)):
            continue
        if "|" in s:
            scope = [pos, line.end()]
            if scope not in data.setdefault("status_limits", []):
                data["status_limits"].append(scope)
        for key, loc in pairs:
            if key not in seen:
                record(data, key, loc)
                seen.add(key)
    data["condition_spans"].sort()
    return data
