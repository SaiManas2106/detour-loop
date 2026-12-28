"""Classify mentions in structured fields and prose with a single local fitted model."""
from dataclasses import replace
import json
from pathlib import Path
import re

from language import canonical
from outage_mentions import mentions, Mention, _SPLIT
import mention_model as mm

WEIGHTS = Path(__file__).resolve().parent / "data/structured-weights.json"

# These forms can occur in equipment registers. Capture the literal name,
# without expanding ranges or completing an omitted prefix from a prior row.
_NUMBER = r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"
_PART = r"(?:[A-Z]{1,5}\d{1,5}-[A-Z]{0,4}\d{1,5}[A-Z]?)"
_ITEM = r"(?:[A-Z]{1,5}-?\d{1,5}[A-Z]?|\d{1,5}[A-Z]?|[A-Z])"
_SEP = r"(?i:[ \t]*(?:,[ \t]*(?:(?:and|or)[ \t]+)?|[/&+]|(?:and|or)\b)[ \t]*)"
_NO = r"(?i:(?:nos?\.?|numbers?)\s*)?#?\s*"
_NOUN = r"\b(?i:(?:passenger\s+)?(?:elevator|lift|elev)s?\.?)"
_EXTRA = (
    (re.compile(r"\b(" + _PART + r")\b"), 1),
    (re.compile(_NOUN + r"\s+" + _NO + r"(" + _NUMBER + r")\b", re.I), 1),
    (re.compile(r"\b(?i:(?:(?:passenger|elevator|lift)\s+)?cars?)\s+#?(\d{1,5})\b"), 1),
    (re.compile(r"\b(" + _ITEM + r")(?:" + _SEP + _ITEM + r")+\s+" + _NOUN), 1),
    (re.compile(_NOUN + r"\s+\d{1,5}\s*\(([A-Z]{1,4}\d{1,5})\)"), 1),
)
_NEXT = re.compile(_SEP + _NO + "(" + _PART + "|" + _ITEM + r"|(?i:" + _NUMBER + r"))\b")
_SIMPLE = re.compile(_ITEM + r"\b")
_NOUN_RE = re.compile(_NOUN + r"[\s:(]*" + _NO + "$")
_FIELD = re.compile(r"^\s*([^\n:|\t]{2,45}):\s+")


def _extra(text):
    for i, (rx, group) in enumerate(_EXTRA):
        if i == 2 and not re.search(_NOUN, text):
            continue
        for match in rx.finditer(text):
            start, end = match.span()
            if i == 0:
                # A hyphenated suffix can belong to a room, date or platform.
                noun = _NOUN_RE.search(text[:start])
                if not noun and not (re.search(_NOUN, text) and re.search(r"-[A-Z]+\d", match[1])):
                    continue
                if noun:
                    start = noun.start()
            if i == 1 and match[1].islower() and re.match(
                    r"\s+(?:at a time|of|day|floor|level|stop|step)\b", text[end:]):
                continue
            if i == 3:
                # A series before the noun needs a letter-number equipment
                # family. Dates, "G/F lift" and paired platforms are common.
                if not re.match(r"[A-Z]+\d", match[group]):
                    continue
                codes = tuple((canonical(m[0]), *m.span()) for m in _SIMPLE.finditer(text, start, end))
            else:
                codes = ((canonical(match[group]), *match.span(group)),)
            yield start, end, codes


def _spans(text):
    spans = []
    for m in mentions(text):
        a, b = m.codes[0][1], m.codes[-1][2]
        # G/F, B/F and similar floor labels immediately before "lift".
        if m.style == "prefix" and a and text[a - 1] == "/":
            continue
        spans.append((a, b, m))
    for a, b, codes in _extra(text):
        if any(s <= a and e >= b for s, e, _ in spans):
            continue
        spans = [(s, e, m) for s, e, m in spans if e <= a or b <= s]
        left = _SPLIT.split(text[:a])[-1].strip()
        right = _SPLIT.split(text[b:], maxsplit=1)[0].strip()
        spans.append((a, b, Mention(codes, left[-350:], right[:350], "", "", "direct")))
    # Extend lists in which a repeated "No." interrupts the older grammar.
    end = 0
    for a, b, m in sorted(spans, key=lambda x: x[0]):
        if a < end:
            continue
        codes = m.codes
        end = b
        while nxt := _NEXT.match(text, end):
            if re.match(r"\s+(?:hours?|levels?|floors?|minutes?|days?|steps?|stops?|escalators?|stairs?|platforms?|gates?|buses|trains?)\b", text[nxt.end():], re.I):
                break
            end = nxt.end()
            codes += ((canonical(nxt[1]), *nxt.span(1)),)
        if codes != m.codes:
            m = replace(m, codes=codes, right=_SPLIT.split(text[end:], maxsplit=1)[0].strip()[:350])
        yield m


def contextualize(text):
    """Attach the printed header of the same column, never a neighboring row's values."""
    headings = {}
    fields = {}
    offset = 0
    for line in text.splitlines(keepends=True):
        delim = "\t" if "\t" in line else "|"
        cells = line.strip("\r\n").split(delim)
        key = (delim, len(cells))
        if len(cells) > 1:
            if all(cell.strip() and not re.search(r"\d", cell) for cell in cells) and key not in headings:
                headings[key] = cells
            elif key in headings:
                fields[offset] = (delim, headings[key])
        elif line.strip():
            headings.clear()
        offset += len(line)
    for m in _spans(text):
        a, b = m.codes[0][1], m.codes[-1][2]
        start = text.rfind("\n", 0, a) + 1
        line = text[start:].split("\n", 1)[0]
        if start in fields and b <= start + len(line):
            delim, headers = fields[start]
            col = text[start:a].count(delim)
            # A noun in a column header can otherwise consume a numeric
            # building number at the start of the row below it.
            if (not text[start:a].strip() and m.style == "direct"
                    and re.search(r"\b(?:lift|elevator)s?\s*$", text[:start], re.I)
                    and re.match(r"\s+(?:elev|lift|elevator)\b", text[b:], re.I)):
                continue
            left = m.left.split(delim)[-1].strip() if not text[start:a].endswith(delim) else ""
            right = m.right.split(delim)[0].strip() if text[b:b+1] != delim else ""
            m = replace(m, left=headers[col].strip() + ": " + left, right=right)
        elif field := _FIELD.match(line):
            name = field[1].strip()
            if a >= start + field.end() and name not in m.left:
                m = replace(m, left=name + ": " + m.left)
        yield m


def predict(text, weights):
    scores, evidence = {}, {}
    for m in contextualize(text):
        p = round(mm.prob(sum(weights.get(k, 0) * v for k, v in mm.features(m).items())), 8)
        for code, a, b in m.codes:
            if code not in scores or p > scores[code]:
                scores[code], evidence[code] = p, [a, b]
    return dict(model=sorted(k for k, p in scores.items() if p >= mm.THRESHOLD),
                scores=scores, evidence=evidence)


def load():
    saved = json.loads(WEIGHTS.read_bytes())
    if saved["threshold"] != mm.THRESHOLD:
        raise ValueError("Check structured reader version")
    return saved["weights"]
