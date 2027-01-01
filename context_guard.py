"""Verify a proposed replacement against the request and its earlier context.
The removed text can reveal a lost constraint. It cannot provide positive evidence.
"""
from dataclasses import dataclass
import re

from complete_answer import decide
from evidence_scope import normal
from passage_support import Decision
from sentence_witness import anchors, pattern, locate


# These concern what the passenger is asking about, not a particular station or operator.
FACETS = {
    "place": r"where|location|which (?:gate|stop|platform|bay|terminal|entrance)",
    "amount": r"how much (?:is|are|does|do|will)|cost|price|rate|fee",
    "frequency": r"frequency|how often|how frequently",
    "meal": r"meal\w*|lunch\w*|food|eat\w*|catering|breakfast|dining|snacks?|refreshments?",
    "payment": r"pay\w*|paid|cash|coins?|card\w*|contactless",
    "capacity": r"weight|maximum|capacity|how many|how big|how large|dimension\w*",
    "booking": r"book\w*|reserv\w*",
    "amendment": r"chang\w*|amend\w*|reschedul\w*|modify",
    "cancellation": r"cancel\w*|refund\w*|reimburs\w*",
    "storage": r"stor\w*|stow\w*|locker\w*|compartment\w*|racks?",
    "ownership": r"shared|sharing|exclusive|privately|sole use",
    "entry": r"arrivals?|enter\w*|go in|come in|entrance\w*|inbound|entry|admi\w*",
    "exit": r"exit\w*|outbound|leave|way out|leaving",
    "access": r"wheelchair\w*|accessib\w*|step.free|mobility|disabled|ramp\w*",
    "guarantee": r"guarantee\w*|always|every time|certain\w*|regardless|unconditional\w*",
    "airport": r"airport|airfield|air terminal",
    "harbour": r"port|harbou?r|pier|docks?|wharf",
    "hospital": r"hospital|clinic|medical (?:centre|center)",
    "elevated": r"upper|high (?:doors?|gates?|entrance|level)|upstairs|top floor|higher level",
    "lower": r"lower (?:doors?|gates?|entrance|level)|downstairs|ground level|ground floor",
    "cause": r"why|reason\w*|caus\w*",
}
EXPRESS = {
    "amount": r"price\w*|cost\w*|charg\w*|free|complimentary|dollars?|pounds?|euros?|fare\w*|fee\w*|pay\w*|\d+",
    "frequency": r"regular\w*|every|hourly|daily|weekly|times?|minutes?|hours?|interval\w*|per|once|twice",
    "capacity": r"\d+|one|two|three|four|five|six|seven|eight|nine|ten|single|double|unlimited|limits?",
    "guarantee": r"depend\w*|subject to|except\w*|unless|sometimes|if|cannot|weather permitting|condition\w*",
    "cause": r"because|due to|as a result|maintenance|fault|repair\w*",
}
CONTEXT = {k: pattern(v) for k, v in FACETS.items()}
CUES = {k: pattern(v) for k, v in EXPRESS.items()}
GENERIC = set("train travel transfer bus rail station stop tour boat vehicle ticket trip group passenger"
              " private journey terminal time day coach car place company departure arrival route ride"
              " operator area board way people booking service option transfer start".split())
ROUTE = pattern(r"northbound|southbound|eastbound|westbound|inbound|outbound|local|express")
TIME = pattern(r"(?:[01]?\d|2[0-3])(?::[0-5]\d)?\s*(?:am|pm)|[012]?\d:[0-5]\d|midnight|noon")
SPAN = pattern(r"between|until|from|before|after|closed|opens?|only|starts?|ends?|earlier|later|to")


@dataclass(frozen=True)
class Review:
    prior: Decision
    current: Decision
    checked: Decision
    reasons: tuple


def times(text):
    """Match both 24-hour and 12-hour references. Leave relative dates for manual review."""
    result = []
    for raw in TIME.findall(normal(text)):
        v = raw.replace(" ", "")
        if v in ("midnight", "noon"):
            result.append(0 if v == "midnight" else 720)
            continue
        clock = v.rstrip("amp")
        h, _, m = clock.partition(":")
        hh = int(h)
        if v != clock:
            hh = hh % 12 + 12 * v.endswith("pm")
        if hh < 24:
            result.append(hh*60+int(m or 0))
    if result:
        return result
    for h, period in re.findall(r"\b(1[0-2]|[1-9]) in the (morning|afternoon|evening)\b", normal(text)):
        result.append((int(h) % 12 + 12 * (period != "morning")) * 60)
    return result


def issues(question, removed, candidate, lead=""):
    q, before, now = map(normal, (question, removed, candidate))
    terms = anchors(q) - GENERIC
    common = terms & anchors(before)
    shared = terms & anchors(now)
    flags = []
    if common and not shared:
        flags.append("missing_subject")
    if len(common) >= 2 and len(common & shared)*2 < len(common):
        flags.append("lost_context")
    for key, rx in CONTEXT.items():
        if not rx.search(q) or rx.search(now):
            continue
        if key in CUES and CUES[key].search(now):
            continue
        if rx.search(before) or key in ("frequency", "guarantee", "capacity"):
            flags.append("missing_"+key)
    if pattern(r"that|those|this|it|there|they|them|its|same").search(q):
        for key in ("airport", "harbour", "hospital", "elevated", "lower"):
            rx = CONTEXT[key]
            if rx.search(normal(lead)) and rx.search(before) and not rx.search(now):
                flags.append("lost_referent")
    for direction, opposite in (("entry", "exit"), ("exit", "entry")):
        if CONTEXT[direction].search(q) and CONTEXT[opposite].search(now) and not CONTEXT[direction].search(now):
            flags.append("opposite_direction")
    if (set(ROUTE.findall(q)) & set(ROUTE.findall(before))) - set(ROUTE.findall(now)):
        flags.append("service_variant")
    # A time interval wholly before or after a requested instant does not establish access then.
    clock = times(q)
    other = times(now)
    if len(clock) == 1 and len(other) == 2 and SPAN.search(now):
        a, b = other
        requested = clock[0]
        if (a < b and not a <= requested <= b) or (a > b and b < requested < a):
            flags.append("time_scope")
    if locate(question, candidate).kind in ("missing_value", "missing_property",
                                              "time_without_distance", "count_without_names"):
        flags.append("wrong_detail")
    return tuple(flags)


def verify(question, lines, signals, labels, removed, lead=""):
    """Compare one immutable snapshot in two states. Never silently pick a runner-up."""
    if len(lines) < 3 or removed not in lines:
        raise ValueError("Check at least two surviving passages and one named withdrawal")
    prior = decide(question, lines, signals, labels)[1]
    left = {k: t for k, t in lines.items() if k != removed}
    votes = {k: labels[k] for k in left}
    active = tuple({k: scores[k] for k in left} for scores in signals)
    current = decide(question, left, active, votes)[1]
    k = current.line
    if k is None or k == prior.line:
        return Review(prior, current, current, ())

    flags = issues(question, lines[removed], left[k], lead)
    scores, spans, checks, topics = active
    label = votes[k]
    weak = sum(n < 0 for n in (*scores[k], checks[k], spans[k]))
    different = label == "unrelated" and (weak >= 2 or topics[k] < .65)
    lost = bool(flags) and label in ("partial", "unrelated")
    specific = any(f.startswith("missing_") and f != "missing_subject" for f in flags)
    specific |= bool({"service_variant", "time_scope", "opposite_direction", "lost_referent"} & set(flags))
    unsupported = (lost and (specific or weak >= 2 or (label == "unrelated" and "missing_subject" in flags))
                   or (different and weak >= 3))
    if not unsupported:
        return Review(prior, current, current, flags)
    # A failed check is a reason to defer, not by itself a reason to ask the operator.
    quiet = all(votes[j] == "unrelated" and scores[j][1] < 0 and checks[j] < 0 for j in left)
    checked = Decision("ask" if quiet else "abstain", basis="context_changed")
    return Review(prior, current, checked, flags or ("weak_replacement",))
