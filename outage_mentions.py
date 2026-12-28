"""Group literal asset names and extract their local context for learning."""
from dataclasses import dataclass
import re

from language import candidates, canonical
from outage_tokens import EXPANDED

# Reverse-order codes, including "the R2 elevator" and "#17 lift".
_PREFIX = re.compile(
    r"(?<![\w-])#?([A-Z]{1,5}-?\d{1,5}[A-Z]?|\d{1,5}(?:-\d{1,5})?|[A-Z])"
    r"[ \t]+(?i:(?:passenger[ \t]+)?(?:elevator|lift)s?)\b")
# Unqualified alphanumerics are only candidates in a repeated asset family.
# Exclude floor, platform and year formats without an equipment noun.
_FAMILY = re.compile(r"(?<![\w-])([A-Z]{2,5})-(\d{1,5})(?![\w-])")
_HASH = re.compile(r"(?<!\w)#([A-Z]{0,4}\d{1,5}[A-Z]?\b|[A-Z]\b)")
_WORD = re.compile(r"\b(?i:(?:lift|elevator)\s+(?:(?:number|no\.?)\s+)?)"
                   r"(Zero|One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|Eleven|Twelve|"
                   r"ZERO|ONE|TWO|THREE|FOUR|FIVE|SIX|SEVEN|EIGHT|NINE|TEN|ELEVEN|TWELVE)\b")
_JOIN = re.compile(r"\s*(?:[,/&+]|(?:and|or)\b)\s*(?:(?:and|or)\s+)?", re.I)
_SPLIT = re.compile(r"(?<=[.!?;])(?:\s+|$)|\n+|"
                    r"(?:,|\bbut\b|\binstead\b,?)\s*(?=(?:please\b|(?:passengers|riders|people|users|staff|"
                    r"students|visitors|customers)\b|(?:you\s+(?:may|can|should)\s+)?(?:use|take|ride|choose|"
                    r"avoid|do\s+not|go|walk|proceed|follow|access|enter|exit)\b))", re.I)


@dataclass(frozen=True)
class Mention:
    codes: tuple  # (canonical code, start, exclusive end) for each token
    left: str
    right: str
    before: str
    after: str
    style: str


def _groups(text):
    primary = list(candidates(text, rules=EXPANDED))
    spans = [(a, b, tuple((canonical(raw), i, i + len(raw)) for raw, i in group), "direct")
             for a, b, group in primary
             if not re.search(r"(?i)\b(?:lift|elevator)s?\.\s+", text[a:group[0][1]])]
    families = {}
    for m in _FAMILY.finditer(text):
        families.setdefault(m[1], set()).add(m[2])
    for pattern, kind in ((_WORD, "word"), (_PREFIX, "prefix"), (_FAMILY, "family"), (_HASH, "hash")):
        for m in pattern.finditer(text):
            if kind == "family" and len(families[m[1]]) < 2:
                continue
            if kind == "hash" and not re.search(r"\b(?:lift|elevator)s?\s*#\w", text, re.I):
                continue
            if any(a < m.end() and b > m.start() for a, b, _, _ in spans):
                continue
            k = 0 if kind == "family" else 1
            if kind == "prefix" and m[1].isdigit() and not m[0].startswith("#"):
                # "Platform 2 lift" and counts are not equipment labels.
                continue
            spans.append((m.start(), m.end(), ((canonical(m[k]), *m.span(k)),), kind))
    spans.sort()
    merged = []
    for a, b, codes, kind in spans:
        if merged and kind in ("family", "hash") and _JOIN.fullmatch(text[merged[-1][1]:a]):
            prev = merged.pop()
            merged.append((prev[0], b, prev[2] + codes, prev[3]))
        else:
            merged.append((a, b, codes, kind))
    return merged


def mentions(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 16000:
        raise ValueError("Provide one nonempty notice up to 16,000 characters.")
    for start, end, codes, kind in _groups(text):
        left = _SPLIT.split(text[:start])
        right = _SPLIT.split(text[end:], maxsplit=2)
        here = left[-1].strip()
        before = next((p.strip() for p in reversed(left[:-1]) if p.strip()), "")
        # Preserve verbs wrapped to the previous line in posted signs.
        if (not here and text[:start].rstrip(" \t").endswith("\n")
                and re.search(r"\b(?:the|use|take|via|ride|board|either|to|using|alternate|available)$", before, re.I)):
            here, before = before, ""
        yield Mention(codes, here[-350:], right[0].strip(" \t,.:;()'\"’”")[:350],
                      before[-150:], right[1][:150].strip() if len(right) > 1 else "", kind)
