"""Bind a printed asset, an intended audience or a place to a single instruction."""
import re
import unicodedata

from qualified_lifts import ABBR, BLOCK, CUE, PREMISE, REVERSE, SENTENCE, WIDE, relax, unasserted

# A circled number can normalize to two characters. Match on the original
# code points and normalize only the matched token, never the source string.
CODE = r"(?:[a-z]{1,5}-?[0-9]{1,6}[a-z]?|[0-9]{1,5}-[0-9]{1,5}|[0-9]{1,6}[a-z]?|[①-⑳])"
TOKEN = re.compile(CODE, re.I)
END = r"(?![\w./–—-]|\s*[/–—-]\s*\d)"
LABEL = rf"(?:(?:no|number)\s+)?#?\s*{CODE}{END}"
GROUP = re.compile(rf"\b(?P<noun>lifts?|elevators?)\s+(?P<ids>{LABEL}"
                   rf"(?:(?:\s*(?:&|,)\s*(?:and\s+)?|\s+and\s+){LABEL}){{0,9}})", re.I)
TABLE = re.compile(rf"(?P<prefix>(?:[\w-]{{1,16}}\s+){{0,4}})(?:elevator|lift)\s+#?({CODE})"
                   r"\s*\|\s*(?:out of service|closed|offline|unavailable)\s*(?:\||$)", re.I)
CLOSED = re.compile(r"(?:is|are|will be|remains?|will remain)\s+(?:temporarily\s+)?"
                    r"(?:off[ -]?line|closed|unavailable|out of (?:service|order)|"
                    r"down for (?:maintenance|repair[s]?|inspection|work|replacement))\b", re.I)
SITE = re.compile(r"(?:in|at|inside|near|serving|on)\s+[\w '&()’/-]{1,85}\s+", re.I)
AMBIGUOUS = re.compile(r"\b(?:or|if|unless|when|while|only|not|never|use|take|from|between|"
                       r"whether|may|might|would|instead|via|neither|escalators?|lifts?|elevators?|"
                       r"staff|employees|freight|goods|except|formerly|reopened|no longer)\b", re.I)
AVAILABLE = re.compile(r"\s+(?:will be|is|remains?)\s+available\s+"
                       r"(?:to (?:provide access|access|reach|serve)|at |from |for |on |in )", re.I)
COMMAND = re.compile(r"\b(?:use|take|ride|access via|go to|proceed to)\s+(?:the\s+)?"
                     r"(?:(?:other|alternative|alternate|passenger|accessible)\s+)?"
                     r"(?:elevator|lift)\b", re.I)
UNIT = re.compile(rf"\s+(?:no\s+)?#?({CODE}){END}", re.I)
SIDE = r"(?:(?:north|south|east|west)(?:east|west|bound|ern)?|main|upper|lower|opposite|other|side|central)"
TAG = r"(?:[a-z]?[0-9]{1,4}[a-z]?|[a-z])\b"
TAGS = rf"{TAG}(?:(?:\s+(?:and|or|to)\s+|\s*[/&–-]\s*){TAG}){{0,5}}"
POINT = re.compile(
    rf"\s+(?:at|on|by|near|beside|next to|outside|in|opposite|along|inside)\s+(?:the\s+)?"
    rf"(?P<place>(?:(?:platforms?|tracks?|entrances?|exits?|gates?|concourse|piers?|bay)\s+{TAGS}"
    rf"|{SIDE}\s+(?:end|side)\s+of\s+(?:the\s+)?(?:platform|station|concourse|building|bridge)(?:\s+{TAG})?"
    rf"|{SIDE}\s+(?:entrance|exit|platform|gate|concourse|lobby|ticket hall|end|side|footbridge)"
    rf"|(?:[A-Z][\w'’-]{{1,24}}\s+){{1,4}}(?:Street|Road|Avenue|St|Rd|Bridge)\s+(?:entrance|exit|gate|concourse)))\b",
    re.I)
DANGER = re.compile(r"\b(?:not|closed|unavailable|out of service|emergenc(?:y|ies)|fire|freight|goods|"
                    r"(?:staff|employees|personnel) only|only (?:staff|employees|personnel))\b", re.I)
RANGE = re.compile(r"^\s*(?:to|through|until|[-–—/~])\s*#?\d", re.I)
AUDIENCE = re.compile(r"(?:\bfor (?:step[- ]free|lift|elevator|accessible|wheelchair|level|barrier[- ]free) access\b"
                      r"|\b(?:patients?|travell?ers?|customers?|visitors?|passengers?|riders?|people|users?)"
                      r"\s+(?:with|needing|requiring|receiving|undergoing|using|who|going|heading|travell?ing|for)\b"
                      r"|\b(?:step[- ]free|wheelchair|accessible) (?:access|route)\s*:)", re.I)
DIRECT = re.compile(r"(?:^|[,:\u2014]\s*|\b(?:can|may|should|must)\s+)(?:please\s+)?$", re.I)


def key(token):
    token = unicodedata.normalize("NFKC", token).upper()
    return re.sub(r"(?<=[A-Z])-(?=\d)", "", token)


def absolute(offset, span):
    return [offset + x for x in span]


def status(s, start, data, record):
    row = TABLE.match(s)
    if row and not AMBIGUOUS.search(row["prefix"]):
        record(data, key(row[2]), absolute(start, row.span(2)))
        return
    for hit in GROUP.finditer(s):
        intro, right = s[:hit.start()], s[hit.end():]
        tokens = list(TOKEN.finditer(s, *hit.span("ids")))
        if (AMBIGUOUS.search(intro) or len({key(t[0]) for t in tokens}) != len(tokens)
                or re.match(r"\s*(?:or\b|through\b|to\s+#?\d)", right, re.I)):
            continue
        if len(tokens) == 1 and hit["noun"].lower().endswith("s"):
            continue  # ambiguous plural such as lifts 3-6
        if len(tokens) == 1 and AVAILABLE.match(right) and not re.search(
                r"\b(?:if|unless|only|not|use|take|please|closed|unavailable)\b", right, re.I):
            code, span = key(tokens[0][0]), absolute(start, tokens[0].span())
            # An explicitly described option is not a command. Do not remove
            # a separate instruction citing the same ID elsewhere.
            if re.search(r"\b(?:as an alternative|alternatively|for access)\b", intro, re.I):
                if not any(item["span"] == span for item in data.get("availability", [])):
                    data.setdefault("availability", []).append(
                        dict(id=code, span=span, context=[start, start + len(s)]))
                unasserted(data, [(code, span)])
            continue
        rest = right.lstrip()
        match = CLOSED.match(rest)
        if not match:
            candidates = [m for m in CLOSED.finditer(rest) if SITE.fullmatch(rest[:m.start()])]
            if len(candidates) != 1 or AMBIGUOUS.search(rest[:candidates[0].start()]):
                continue
            match = candidates[0]
        tail = rest[match.end():].lstrip(" ,")
        if re.match(r"(?:only|if|unless|when|except|provided that)\b", tail, re.I):
            relax(data, [(key(token[0]), absolute(start, token.span())) for token in tokens])
            limit = [start, start + len(s)]
            if limit not in data.get("status_limits", []):
                data.setdefault("status_limits", []).append(limit)
            continue
        if REVERSE.search(s) or re.search(r"\b(?:if|unless|only|when|except)\b", tail.split(",")[0], re.I):
            continue
        for token in tokens:
            record(data, key(token[0]), absolute(start, token.span()))


def guard(data, span, ids):
    if span not in data["condition_spans"]:
        data["condition_spans"].append(span)
    item = dict(ids=ids, span=span)
    if not any(row["span"] == span and set(ids) <= set(row["ids"]) for row in data.get("qualified", [])):
        data.setdefault("qualified", []).append(item)


def audiences(text, data):
    """Only pair an explicit audience heading with its single, traceable instruction."""
    groups = {}
    for row in data.get("qualified", []):
        label, colon, _ = text[slice(*row["span"])].partition(":")
        if not colon or not AUDIENCE.search(label) or len(row["ids"]) != 1:
            continue
        name = " ".join(label.casefold().lstrip(" ・•-").split())
        groups.setdefault(name, set()).update(row["ids"])
    return {name: next(iter(ids)) for name, ids in groups.items() if len(ids) == 1}


def instructions(s, start, data):
    for action in COMMAND.finditer(s):
        left, right = s[:action.start()], s[action.end():]
        before = re.split(r"[,:\u2014]", left)[-1]
        if BLOCK.search(before) or DANGER.search(before) or PREMISE.search(left):
            continue
        span = [start, start + len(s)]
        restricted = bool(CUE.search(s) or AUDIENCE.search(s))
        point = POINT.match(right)
        if point and not DANGER.search(right[point.end():]):
            place = absolute(start + action.end(), point.span("place"))
            data.setdefault("access_points", []).append(dict(
                place=place, span=span, restriction=restricted,
                key=" ".join(unicodedata.normalize("NFKC", point["place"]).casefold().split())))
            if restricted:
                guard(data, span, [])
            continue
        match = UNIT.match(right)
        if not match:
            continue
        raw = match[1]
        code, source = key(raw), absolute(start + action.end(), match.span(1))
        tail = right[match.end():]
        if RANGE.match(tail) or re.search(r"\b(?:in emergencies only|for emergencies only)\b", tail, re.I):
            unasserted(data, [(code, source)])
            if span not in data.get("status_limits", []):
                data.setdefault("status_limits", []).append(span)
            continue
        if not (restricted or "-" in raw or re.search("[①-⑳]", raw)
                or re.fullmatch(r"\s+until further notice", tail, re.I)):
            continue
        if (code not in data["model"] and DIRECT.search(left) and not DANGER.search(tail.split(",")[0])
                and not re.match(r"\s*(?:\(|[/~-]|to\s+\d+|through\s+\d+|is\b|will\b)", right[match.end():], re.I)):
            data["model"].append(code)
            data["evidence"][code] = source
        if restricted and code in data["model"] and data["evidence"][code] == source:
            guard(data, span, [code])


def apply(text, data, record):
    if not re.search(r"\b(?:lifts?|elevators?)\b", text, re.I):
        return
    plain = ABBR.sub(lambda m: m[0][:-1] + " ", text.translate(WIDE).replace("\u00a0", " "))
    for part in SENTENCE.finditer(plain):
        sentence = part[0].strip()
        if (not sentence or sentence.endswith(("?", "？"))
                or (sentence.endswith(".") and plain[part.end():part.end()+1].isdigit())):
            continue
        start = part.start() + len(part[0]) - len(part[0].lstrip())
        sentence = sentence.rstrip(".!;")
        status(sentence, start, data, record)
        instructions(sentence, start, data)
    data["model"].sort()
    data["condition_spans"].sort()
    for hit in list(data["affected"]):
        if hit["id"] in data["model"]:
            record(data, hit["id"], hit["span"])
