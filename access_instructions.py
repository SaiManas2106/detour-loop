"""Review the access instruction even when the operator gives no lift ID.

The rules only add excerpts for review, except for two explicit, bounded
ride constructions with a printed equipment suffix. No place lookups.
"""
import re

import clause_reader as cr
from access_evidence import guard, key

# Require both a particular passenger need and a concrete action in one
# sentence. A description of an accessible station alone is insufficient.
NEED = re.compile(
    r"\b(?:step[- ]free access|(?:wheelchair(?![- ](?:accessible|friendly))|mobility (?:aid|device))s?|"
    r"reduced mobility|mobility (?:issues|impairments?|needs)|accessible (?:route|access)|"
    r"(?:need|require|requiring|needing)s? (?:an? )?(?:lift|elevator|assistance)|"
    r"(?:unable|cannot|difficulty|struggle) (?:to )?(?:use|using|climb|climbing) (?:the )?stairs|"
    r"ada (?:passengers|customers|riders)|passengers? with disabilities|"
    r"mobilité réduites?|mobilità ridotta|disabilità motoria|movilidad reducida|"
    r"eingeschränkter mobilität|rollstuhlfahrer\w*|fauteuil roulant)\b|"
    r"車[椅いイ][子すス]|휠체어|[輪轮]椅|이동약자", re.I)
ACTION = re.compile(
    r"\b(?:(?:book|request|arrange|reserve) (?:\w+ ){0,3}(?:assistance|travel|transport|taxi|shuttle)|"
    r"(?:contact|ask|notify|call|speak to|see|approach) (?:\w+ ){0,3}(?:staff|personnel|agent|attendant|team|operator)|"
    r"(?:call|phone|dial) [+(]?\d+|(?:be |being )?assist(?:ed|ing) (?:by|customers|passengers|riders)|"
    r"(?:take|use|board|ride|reach|enter|exit|cross|travel|proceed|alight|to access|go|change|transfer) "
    r"(?:\w+ ){0,5}(?:lifts?|elevators?|entrance|exit|crossing|platform|gate|station|bus|shuttle|taxi|train|stairs|bridge)|"
    r"emprunter|utiliser|prendre|contacter|demander|richiedere|utilizzare|rivolgersi|solicitar|utilizar|"
    r"deberán usar|benutzen|nutzen|wenden|nehmen|skorzystać|zalecane)\b|"
    r"ご?利用(?:くだ|下|を|願|して)|お越し|お上がり|(?:이용|탑승|하차)(?:하|해|할|이 가능한)|"
    r"내린 후|(?:请|請)(?:搭|使|乘|改)", re.I)
# The presence of an origin alone does not restrict a route. Look for an
# explicit condition or a choice between different travel modes instead.
ORIGIN = re.compile(
    r"\b(?:if|when|once|after)\b.{0,70}?\b(?:from .{1,60}? to|"
    r"(?:parked|parking|leaving|left|exit(?:ed|ing)?) (?:the |your |a )?(?:car|vehicle)|"
    r"(?:arriv\w*|travel\w*|com\w*) (?:at|from|via|on|by))\b|"
    r"\bw przypadku (?:wejścia|drogi|dojazdu)\b|(?:から|より|方面).{0,26}(?:場合|乗り換えのお客)", re.I)
TERMS = re.compile(r"(?:からのみ|のみ利用|に限り|以外から).{0,32}(?:利用|来館|入場)|"
                   r"(?:에 한해|만 이용|이용 시에만)|\b(?:only (?:via|from|through)|"
                   r"(?:can|may) only (?:be (?:reached|accessed)|enter))\b", re.I)
ROUTE = re.compile(r"\b(?:lifts?|elevators?|entrances?|stations?|platforms?)\b|エレベータ|승강기|엘리베이터|winda|windy", re.I)
MODE = re.compile(r"(?im)^[ \t]*(?P<mode>driving|walking|cycling|public transport(?:ation)?|"
                  r"(?:by )?(?:car|train|bus|tram|metro|rail|taxi|subway|mrt)|on foot)"
                  r"(?: directions)?[ \t]*:?[ \t]*\r?$")
RIDE = re.compile(r"\b(?:take|use|ride|board) (?:the )?(?:passenger )?(?:lift|elevator)s?\b", re.I)

# Recover a Korean disembarkation step or a dedicated Japanese visitor
# lift accompanied by a separate boarding instruction. Never expand ranges.
ALIGHT = re.compile(rf"(?:엘리베이터|승강기)[ \t]*\([ \t]*(?P<id>{cr.UNIT})[ \t]*호기[ \t]*\)"
                    r"[ \t]*에서[ \t]*(?:내린[ \t]*후|내리(?:신|면)|하차[ \t]*후)", re.I)
DEDICATED = re.compile(rf"(?<![a-z0-9～~–―ー\-])(?P<id>{cr.UNIT})号機(?:は|が)?"
                       r"[^。\n、！？]{1,14}専用(?:の)?エレベータ[ー]?(?:です|となります)", re.I)
BOARD = re.compile(r"(?:こちら|このエレベーター?|この号機)(?:で|を|に)[^。！？\n]{0,28}"
                   r"(?:ご利用|お(?:あがり|上がり|乗り))ください")
UNSAFE = re.compile(r"整備|停止|運休|点検|使用禁止|工事|故障|運転休止|使えま|従業員|職員|業者|関係者|"
                    r"スタッフ|立入禁止|中止|休止|閉鎖|運搬|搬入|業務|직원|전용|금지|점검|고장|공사|"
                    r"중단|정지|불가|폐쇄|(?:이용|사용|탑승)하지|내리지|금합니다|마세요|[?？]|"
                    r"\b(?:staff|freight|cargo|closed|repair|avoid|do not)\b", re.I)


def printed_steps(value, row):
    if UNSAFE.search(value) or cr.CARGO_TASK.search(value) or cr.OTHER.search(value):
        return
    blocked = {item["id"] for name in ("staff", "goods", "excluded", "affected", "maintenance",
                                      "warnings", "review_only") for item in row.get(name, []) if "id" in item}
    for pattern in (ALIGHT, DEDICATED):
        for hit in pattern.finditer(value):
            if pattern is DEDICATED:
                if re.search(r"[～~–ー\-]\s*$", value[max(0, hit.start()-6):hit.start()]):
                    continue
                tail = value[hit.end():hit.end()+130]
                instruction = BOARD.search(tail)
                if not instruction or re.search(r"号機|\n\s*\n|を使わず|使わない", tail[:instruction.start()]):
                    continue
            code = key(hit["id"])
            if code in blocked or code in row["model"]:
                continue
            span = list(hit.span("id"))
            cr.emit(row, None, [(code, span)], "ride", span, False)


def mode_sections(value):
    heads = list(MODE.finditer(value))
    if len({h["mode"].casefold() for h in heads}) < 2:
        return
    for i, head in enumerate(heads):
        start = head.end()
        end = min(start + 480, heads[i + 1].start() if i + 1 < len(heads) else len(value))
        body = value[start:end]
        boundary = re.search(r"\n[ \t]*\r?\n|\||\?|^[^\r\n.!?]{1,48}:[ \t]*\r?$", body, re.M)
        if boundary:
            body = body[:boundary.start()]
        if body.count("\n") > 6:
            body = "\n".join(body.split("\n")[:7])
        step = RIDE.search(body)
        if step:
            stop = re.search(r"[.!?;\n]", body[step.end():])
            yield head.start(), start + (step.end()+stop.start() if stop else len(body))


def apply(text, row):
    value = text.translate(cr.WIDE)
    printed_steps(value, row)

    def mark(left, right):
        if any(a < right and b > left for a, b in row["condition_spans"]):
            return
        ids = sorted(code for code in row["model"] if left <= row["evidence"][code][0] < right)
        guard(row, [left, right], ids)

    for left, right in mode_sections(value):
        mark(left, right)
    for match in cr.SENTENCE.finditer(value):
        clause = match[0]
        if len(clause) > 400 or any(s in clause for s in ("?", "？", "|")):
            continue
        if ((NEED.search(clause) or ORIGIN.search(clause)) and ACTION.search(clause)
                or TERMS.search(clause) and ROUTE.search(clause)):
            mark(match.start() + len(clause) - len(clause.lstrip()), match.end())
    row["condition_spans"].sort()
    row["model"].sort()
    return row
