"""Read dated equipment changes without picking a date for the editor."""
import re

# Preserve code-point offsets and leading zeros, including in full-width text.
WIDTH = str.maketrans("０１２３４５６７８９（）", "0123456789()")
LIFT = r"(?:電梯|电梯|升降機|升降机)"
LABEL = re.compile(rf"(?:\([ \t]*([0-9]{{1,5}})[ \t]*[號号][ \t]*\)|"
                   rf"(?<![A-Za-z0-9.、~～至\-])([0-9]{{1,5}})[ \t]*[號号])[ \t]*{LIFT}")
DATE = re.compile(r"(?<![0-9])(?:[0-9]{2,4}[ \t]*年[ \t]*)?(?:0?[1-9]|1[0-2])[ \t]*月[ \t]*"
                  r"(?:0?[1-9]|[12][0-9]|3[01])[ \t]*日")
WORK = re.compile(r"施工|維修|维修|檢修|检修|停用|停駛|停驶|封閉|封闭|暫停|暂停")
CHANGE = re.compile(r"(?:請|请)?改(?:搭乘|搭|用|乘)(?:[東东西南北左右]側?|[东西南北左右]侧|旁邊|旁边|"
                    r"附近|另一部|鄰近|邻近)?[ \t]*$")
BLOCK = re.compile(r"請問|请问|是否|或許|或许|如果|假如|可能|取消|延期|若|禁止|不得|不要|勿|不可|無法|无法|"
                   r"不|无需|無需|無須|未|改為|改为|恢復|恢复|完工|完成|完畢|正常|照常|可用|開放|开放|停工|"
                   r"暫緩|暂缓|僅限|仅限|員工|员工|專用|专用|"
                   r"貨|货|消防|[？?]|出入口|出口|入口|月台|車廂|车厢")
ADJACENT = re.compile(r"(?:[、~～\-至到及和]|[0-9]樓)[ \t]*$")
JP_WORK = re.compile(r"エレベーター?[ \t]*(?:No[.．]?[ \t]*)?([0-9]{1,5})[ \t]*号機"
                     r"(?:更新|改修|交換|修繕|取替)工事", re.I)
JP_STOP = re.compile(r"エレベーター?(?:が|は|を)(?:使用不可|ご?利用不可|使用停止|運転停止|運転休止|"
                     r"ご?利用いただけません)(?:となり|になり|です|します|[。\n]|$)")


def label(match, origin):
    group = 1 if match[1] else 2
    return match[group], [p + origin for p in match.span(group)]


def windows(value):
    """Require one dated works clause and exactly one explicit substitution."""
    if not any(k in value for k in ("電梯", "电梯", "升降機", "升降机")):
        return
    for line in re.finditer(r"[^。！\r\n；;]+", value):
        s = line[0]
        if "改" not in s or BLOCK.search(s):
            continue
        mentions = list(LABEL.finditer(s))
        if len(mentions) != 2:
            continue
        a, b = mentions
        lead, middle, tail = s[:a.start()], s[a.end():b.start()], s[b.end():].strip()
        if (ADJACENT.search(lead) or not CHANGE.search(middle)
                or not WORK.search(re.split(r"[，,]", middle, maxsplit=1)[0])
                or re.search(r"(?:電梯|电梯|升降機|升降机|電扶梯|电扶梯|樓梯|楼梯)", lead + middle)
                or (tail and not re.fullmatch(r"(?:通行|上下樓|上下楼|進出|进出|[，,]謝謝|[，,]谢谢)", tail))):
            continue
        dates = list(DATE.finditer(s, 0, b.start()))
        if not 1 <= len(dates) <= 2:
            continue
        start = line.start()
        closed, closed_span = label(a, start)
        use, use_span = label(b, start)
        yield dict(closed=closed, closed_span=closed_span, use=use, use_span=use_span,
                   date_spans=[[start + p for p in hit.span()] for hit in dates], span=list(line.span()))


def schedule(value):
    """A numbered elevator project needs its own explicit suspension, before another row."""
    for match in JP_WORK.finditer(value):
        end = min(len(value), match.end() + 180)
        text = value[match.end():end]
        stop = JP_STOP.search(text)
        if not stop:
            continue
        between = text[:stop.start()]
        if (not DATE.search(between) or between.count("\n") > 3 or
                re.search(r"ません|限りません|[？?]", text[stop.end():stop.end()+7]) or
                re.search(r"エスカレーター?|エレベーター?|号機|場合|もし|中止|復旧|完了|[？?。]", between)):
            continue
        yield match[1], list(match.span(1)), [match.start(), match.end() + stop.end()]


def apply(text, data, record):
    if not any(k in text for k in ("電梯", "电梯", "升降機", "升降机", "エレベータ")):
        return
    value = text.translate(WIDTH)
    periods = list(windows(value))
    stops = list(schedule(value)) if "エレベータ" in text else []
    if not periods and not stops:
        return
    if periods:
        data["work_windows"] = periods
        alternatives = {item["use"] for item in periods}
        for item in periods:
            key = item["use"]
            if key not in data["model"]:
                data["model"].append(key)
                data["evidence"][key] = item["use_span"]
            data["condition_spans"].append(item["span"])
            # A different period may legitimately recommend this same unit.
            # Keep its closure in that period. Never remove an existing warning.
            if item["closed"] not in alternatives or item["closed"] == key:
                record(data, item["closed"], item["closed_span"])
        data["model"].sort()
        for hit in list(data["affected"]):
            if hit["id"] in alternatives:
                record(data, hit["id"], hit["span"])
    for key, span, context in stops:
        record(data, key, span)
        data["condition_spans"].append(context)
    if data["condition_spans"]:
        data["condition_spans"] = [list(span) for span in sorted(set(map(tuple, data["condition_spans"])))]
