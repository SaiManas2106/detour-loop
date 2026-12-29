"""Editorial safeguards for free-form text. These spans never add a passenger ID."""
import re

import clause_reader as cr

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
