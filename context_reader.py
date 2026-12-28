"""Local notice reader with explicit conflict evidence and separate descriptive leads."""
import json
from pathlib import Path
import re

import notice_reader as prior
import map_reader
import bulletin_reader

WEIGHTS = Path(__file__).resolve().parent / "data/context-weights.json"
THRESHOLD = prior.THRESHOLD
contextualize = prior.contextualize
# A status after the equipment's parenthesized description belongs to that
# equipment. Do not extend attribution across a new instruction.
OUT = re.compile(r"^[ \t)]*(?:\([^()\n]{1,130}\)[ \t]*)?(?:(?:is|are|remains?)\s+)?"
                 r"(?:(?:temporarily|currently|still)\s+)?(?:unavailable|out of service|closed)\b", re.I)
EL = re.compile(r"EL\d{1,5}[A-Z]?\Z", re.I)
MOVE = re.compile(r"\b(?:use|take|via|follow)\s*(?:nearby\s*)?$", re.I)
WAIT = re.compile(r"^[ \t)]*(?:only\s+)?(?:once|after|when|if)\s+(?:it\s+)?"
                  r"(?:is\s+)?(?:reopens?|reopened|back in service|restored|operating)\b", re.I)
SHORT_VETO = re.compile(r"\b(?:do not|don['’]t|never|avoid)\s+(?:(?:use|take|ride|using)\s+)?$", re.I)
VETO = re.compile(r"\b(?:avoid|not|never|instead of|cannot|closed|unavailable|don't|don’t)\b", re.I)
LOCATION = re.compile(r"^(?:to [^.!?\n,]{1,95} )?(?:is |are )?located (?:at|on|near|in)\b", re.I)
TRIP = re.compile(r"\b(?:travel|proceed|exit|take|transfer|board|walk|follow)\b", re.I)
# Descriptions are prompts for a human. They never identify equipment.
EQUIPMENT = re.compile(r"\b(?:elevators?|lifts?|aufz(?:ug|üge|ügen)|fahrst(?:uhl|ühle)|ascenseurs?)\b", re.I)
DIRECTION = re.compile(
    r"\b(?:use|take|utili[sz]e|via|follow|using|instead|available to use|alternative|"
    r"alternativ|nutzen|benutzen|nutzbar|genutzt|benutzt|empfohlen|zur verfügung|"
    r"utilisez|utiliser|empruntez|emprunter|prenez)\b", re.I)
NEGATIVE = re.compile(r"\b(?:don['’]t|do not|avoid|never|cannot|unable|no other|out of service|"
                      r"unavailable|broken|out of order|angewiesen|geschlossen|nicht|kein\w*|außer betrieb|pas|indisponible)\b", re.I)


def affected(text, m):
    end = m.codes[-1][2]
    return bool(OUT.match(text[end:end+205]))


def features(text, m):
    f = map_reader.features(text, m)
    if affected(text, m):
        f["context:down"] = 1.
    elif all(EL.fullmatch(c) for c, _, _ in m.codes):
        a = m.codes[0][1]
        if not VETO.search(m.left[-65:]) and MOVE.search(m.left) and not NEGATIVE.search(m.right[:35]):
            f["context:ride"] = 1.
        if (LOCATION.search(m.right) and TRIP.search(text[max(0,a-500):a])
                and not VETO.search(m.left[-65:]) and not NEGATIVE.search(m.right)):
            f["context:waypoint"] = 1.
    return f


CLOCK = re.compile(r"(?<!\d)(?:[01]?\d|2[0-3])\.[0-5]\d(?!\d)")


def descriptions(text, spans, *, preserve_times=True):
    """Offer one source excerpt per relevant clause. Offsets are Unicode code points."""
    out = []
    # A full stop inside a clock time can otherwise hide a condition or veto.
    # Split on a same-length copy. Always return offsets into the original.
    clauses = CLOCK.sub(lambda m: m[0].replace(".", ":"), text) if preserve_times else text
    for line in re.finditer(r"[^.!?;\n]+", clauses):
        fragment = line[0].strip()
        if not EQUIPMENT.search(fragment) or not DIRECTION.search(fragment) or NEGATIVE.search(fragment):
            continue
        if any(line.start() <= start < line.end() for start in spans):
            continue
        start = line.start() + len(line[0]) - len(line[0].lstrip())
        out.append([start, start + len(fragment)])
    return out


def predict(text, weights, *, preserve_times=True, extract=contextualize):
    warnings, unavailable, seen = [], {}, set()

    def eligible(source):
        for m in extract(source):
            start = m.codes[0][1]
            seen.update(a for _, a, _ in m.codes)
            head = source[max(0, start-120):start]
            tail = source[m.codes[-1][2]:m.codes[-1][2]+90]
            if (prior.PROHIBITION.search(head) or WAIT.search(tail)
                    or (SHORT_VETO.search(head) and EL.fullmatch(m.codes[0][0]))):
                warnings.extend(dict(id=key, span=[a,b]) for key,a,b in m.codes)
                continue
            if affected(source, m):
                for key, a, b in m.codes:
                    unavailable.setdefault(key, []).append([a,b])
                # Keep the location of an explicit outage even if a detour
                # field biases the classifier toward a positive decision.
                if "field:option" in map_reader.features(source, m):
                    warnings.extend(dict(id=key, span=[a,b]) for key,a,b in m.codes)
                    continue
            yield m

    data = bulletin_reader.classify(text, weights, eligible, features)
    conflicts = {c["id"]: c for c in data["conflicts"]}
    for key in data["model"]:
        spans = [s for s in unavailable.get(key, ()) if s != data["evidence"][key]]
        if spans:
            item = conflicts.setdefault(key, dict(id=key, affected_spans=[],
                                                   recommendation_span=data["evidence"][key]))
            item["affected_spans"] += [s for s in spans if s not in item["affected_spans"]]
    data.update(warnings=warnings, conflicts=list(conflicts.values()),
                description_spans=descriptions(text, seen, preserve_times=preserve_times))
    return data


def load():
    saved = json.loads(WEIGHTS.read_bytes())
    if saved["threshold"] != THRESHOLD:
        raise ValueError("Check local model version")
    return {**prior.load(), **saved["weights"]}
