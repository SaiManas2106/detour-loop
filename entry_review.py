"""Editorial safeguards for free-form text. These spans never add a passenger ID."""
import re

import clause_reader as cr

# Work affects a particular ID, while a loading heading affects only the
# instruction under it. A review flag never establishes an outage or its dates.
WORK = re.compile(
    rf"\b(?:lift|elevator)\s*#?\s*(?P<id>{cr.UNIT})\s+"
    r"(?:(?:is|remains|will be)\s+)?(?:currently\s+)?(?:undergoing|under)\s+"
    r"(?:(?:planned|major|routine|scheduled)\s+)?"
    r"(?:renovations?|maintenance|repairs?|moderni[sz]ation|refurbishment|construction)\b", re.I)
QUALIFIER = re.compile(
    r"\b(?:if|unless|when|once|while|whether|after|until|suppose|assuming|imagine|might|"
    r"previously|formerly|previous|yesterday|last (?:year|week|month)|not|never|no longer)\b", re.I)
LOADING = re.compile(
    r"(?:loading (?:dock|bay) (?:information|instructions)|(?:event |truck )?"
    r"(?:deliveries|delivery) (?:only|instructions)|freight loading)\s*:?", re.I)
SERVICE = re.compile(r"\b(?:(?:service|freight|goods) (?:lift|elevator)|loading (?:bay|dock)|deliveries)\b", re.I)
PUBLIC = re.compile(r"\b(?:passengers?|public|guests?|visitors?|attendees?|wheelchairs?|accessible|accessibility)\b", re.I)


def _loading_blocks(value):
    """Require a dedicated heading and a logistics cue inside the same block."""
    lines = list(re.finditer(r"[^\n]*\n|[^\n]+$", value))
    for i, heading in enumerate(lines):
        if not LOADING.fullmatch(heading[0].strip()):
            continue
        end = heading.end()
        for line in lines[i+1:i+9]:
            body = line[0].strip()
            if not body or PUBLIC.search(body) or "|" in body or LOADING.fullmatch(body):
                break
            end = line.end()
        if SERVICE.search(value, heading.end(), end):
            yield heading, end


def editorial_screen(text, result):
    """Withhold possible work instructions in the desk only. Preserve raw predictions."""
    if not result["model"]:
        return result
    value = text.translate(cr.WIDE)
    held = {}
    for clause in re.finditer(r"[^.!?;\n]+[.!?;]?", value):
        if clause[0].endswith("?"):
            continue
        for hit in WORK.finditer(value, *clause.span()):
            code = cr.access.key(hit["id"])
            if code not in result["model"] or QUALIFIER.search(value, clause.start(), hit.start()):
                continue
            held[code] = dict(id=code, reason="work", span=list(hit.span("id")),
                              context=list(hit.span()), proposal=result["evidence"][code])
    for heading, end in _loading_blocks(value):
        for code in result["model"]:
            a, b = result["evidence"][code]
            if heading.end() <= a < b <= end:
                held.setdefault(code, dict(id=code, reason="delivery", span=[a, b],
                                           context=list(heading.span()), proposal=[a, b]))
    if not held:
        return result
    return dict(result, model=[k for k in result["model"] if k not in held],
                review_only=sorted(held.values(), key=lambda item: item["span"]))


# Only hint at context the editor should read. Never infer destinations,
# route equivalence or availability from these phrases.
ENTRY = re.compile(
    r"\b(?:from|via|at|through|using|use|enter by|arrive at)\s+(?:the\s+)?"
    r"(?P<place>(?:[\w'-]+\s+){0,3}?(?:entrance|gate|building|garage|parking (?:ramp|lot)|"
    r"car park|street|(?:bus|tram) stop|station|taxi rank)\b(?:\s+[a-z0-9]{1,3}\b(?=\s*[:,.;]|$))?)", re.I)


def unresolved(text, data):
    if not data["model"]:
        return []
    covered = [(r["span"][0], r["span"][0] + len(r["label"])) for r in data.get("approaches", [])]
    origins = {}
    incomplete = False
    for sentence in cr.SENTENCE.finditer(text.translate(cr.WIDE)):
        for found in ENTRY.finditer(sentence[0]):
            if cr.NOUN.search(found[0]):
                continue
            start = sentence.start() + found.start()
            end = sentence.start() + found.end()
            if not any(a <= start and end <= b for a, b in covered):
                incomplete = True
            key = " ".join(found["place"].casefold().split())
            origins.setdefault(key, dict(cue=[start, end], context=list(sentence.span())))
    return list(origins.values()) if len(origins) >= 2 and incomplete else []


def availability(text, data):
    """Supply display context when a reader recorded only a literal ID."""
    result = []
    for item in data.get("availability", []):
        if "context" in item:
            result.append(item)
            continue
        a, b = item["span"]
        end = text.find("\n", b)
        result.append(dict(item, context=[text.rfind("\n", 0, a) + 1, len(text) if end < 0 else end]))
    return result
