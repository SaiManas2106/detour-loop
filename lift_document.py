"""Connect typed equipment mentions across a document without merging separate phases.

The unit of evidence is an occurrence, not a normalized ID. A heading supplies
a subject only to an adjacent status. A list supplies a verb only to its rows.
A rejection invalidates the affected span, never a later independent use.
"""
from dataclasses import dataclass
import re

import lift_locations
import lift_relations as rel
from passenger_scope import suggest, unasserted

rx = rel.pattern
LIFT = r"(?:elevator|lift)"
AUDIENCE = r"(?:staff|employees?|crew|contractors?|personnel|technicians?)"
PRIVATE = rx(rf"(?:access|entry|admission|use)(?: is)? (?:restricted|limited|confined) to (?:authorized |authorised )?{AUDIENCE}\b"
             rf"|(?:for )?{AUDIENCE} only\b|(?:staff|crew|employees?) access only\b"
             r"|(?:for )?(?:emergencies|emergency use|evacuations?|evacuation use|deliveries) only\b")
PUBLIC = rx(r"(?:passengers?|public|customers?|visitors?|guests?)(?: access| instructions?)?\s*:?$")
RETRACT = rx(r"\b(?:withdrawn|rescinded|superseded|revoked|retracted|cancelled|canceled|incorrect|obsolete|no longer valid)\b")
OLD = rx(r"\b(?:former|original|earlier|old|prior|previous|outdated|advice|instructions?|direction|recommendation|guidance|request)\b")
LIST = rx(r"\b(?:use|take|ride|board|choose from|transfer to)\s+(?:any of |one of )?(?:the )?"
          r"(?:following|listed|below)\s+(?:passenger |accessible )?(?:lifts|elevators)\b")
DENY = rx(r"\b(?:only if|unless|except when|if|when|once|might|could|previously|no longer|not|never|avoid|do not|"
          r"restricted|authorized|authorised|permit|without|staff|employees?|deliveries|contractors?|crew|goods|freight|cargo)\b|[?？]")
ROW_START = rx(r"[\s*•·\-\d.)]*(?:passenger |accessible )?$")
STATUS = rx(rf"^(?:(?:this|the|that) (?:passenger )?{LIFT}|it|this unit)\b")
ACTIVE = rx(r"\b(?:we(?:'ve| have| will)?|we are|we are temporarily)(?: temporarily)? "
            r"(?:closed|shut down|close|closing|shutting down|decommissioned) (?:the )?$")
PASSIVE = rx(r"^\s*(?:(?:which|that)\b[^;:?!]{0,88}?\s+)?(?:can|may|should|must) be (?:used|taken)"
             r"(?:\s+(?:instead|to (?:access|reach|get|go|travel)|by (?:visitors|passengers|customers)|for (?:public|access)))\b")
QUESTION = rx(rf"^(?:is|are|has|have|will|would|can|could|was|were)\s+(?:the\s+)?(?:(?:passenger|accessible)\s+)?{LIFT}s?\b")
# NFKC with a one-character guarantee in rel.fold keeps these exact coordinates.
EV = rx(r"(?<![a-z0-9])(?:EV|エレベーター?)\s*(?P<first>\d{1,3})\s*[~〜–]\s*(?P<last>\d{1,3})号機"
        r"を(?:ご)?(?:利用|使用)(?:ください|下さい|願います|お願いします)")
LOCATION = (
    rx(r"\b(?:take|use|ride|board|transfer to)\s+(?:the |an? )?(?P<place>adjacent|neighboring|neighbouring|"
       r"dockside|quayside|landside|airside|roadside|street[- ]side|curbside|waterside|platform[- ]side)"
       r"\s+(?:passenger )?(?:lifts?|elevators?)\b(?!\s*(?:[#№(]|\d|no\.?\s*\d))"),
    rx(r"\b(?:take|use|ride|board|transfer to)\s+(?:the |an? )?(?:lift|elevator)s?\s+"
       r"(?:next to|by|at|near|beside|adjacent to|opposite)\s+(?:the )?"
       r"(?P<place>(?:pedestrian|railway|foot|access|station|transfer|parking|terminal|bus|road|ticket|arrival|departure)[ -]"
       r"(?:bridge|walkway|tunnel|entrance|building|concourse|hall|office|garage|gates?))\b"),
    rx(r"\b(?:aufzug|fahrstuhl|lift)\s+(?:zu|an|bei|für)\s+(?:(?:den|dem|die|das)\s+)?"
       r"(?P<place>(?:gleis(?:e|en)?|bahnsteig(?:e|en)?)\s+\d+[a-z]?(?:\s*(?:und|/|,|&)\s*\d+[a-z]?){0,4})"
       r"\s+(?:ist|bleibt|kann)\b[^.!?;\n]{0,64}\b(?:in betrieb|benutzt werden|genutzt werden|verfügbar)\b"),
)


@dataclass(frozen=True)
class Binding:
    role: str
    code: str
    start: int
    end: int
    reason: str

    def pair(self):
        return self.code, [self.start, self.end]


def mentions(sentence, offset):
    return [m for m in rel.groups(sentence, offset, lift_context=False)
            if m.units and not rel.NOT_EQUIPMENT.search(sentence[:m.start])]


def bind(role, units, reason):
    for code, a, b in units:
        yield Binding(role, code, a, b, reason)


def bindings(value):
    """Finite scope. Adjacent columns share one row, an empty line ends a section."""
    heading, listed, private = (), False, False
    for line in re.finditer(r"[^\n]*(?:\n|$)", value):
        raw = line[0].rstrip("\r\n")
        if not raw.strip():
            heading, listed, private = (), False, False
            continue
        if ("|" in raw or re.fullmatch(r"(?:wing|building|tower|zone|terminal|block)\s+[\w.-]+:?", raw.strip(), re.I)):
            heading, listed, private = (), False, False
        if PUBLIC.fullmatch(raw.strip()):
            private = False
        for a, b in rel.segments(raw):
            s = raw[a:b]
            offset = line.start() + a
            phrase = s.strip(" \t•*-")
            if not phrase:
                continue
            if PUBLIC.fullmatch(phrase):
                private = False
            if PRIVATE.match(phrase):
                private = True
            groups = mentions(s, offset)
            if heading and STATUS.match(phrase) and not DENY.search(phrase):
                # The time clause may describe a different unit returning to service.
                # Preserve date and condition evidence on the original passage.
                predicate = re.split(r"\s+(?:after|before|until|following)\s+", phrase, maxsplit=1, flags=re.I)[0]
                planned = re.search(r"\b(?:is|are) (?:planned|scheduled|set) to be\b", predicate, re.I)
                state = predicate[planned.end():] if planned else predicate
                if rel.classify(rel.signals("", state)) == "closure":
                    yield from bind("closed", heading, "planned" if planned else "heading")
            heading = ()
            if LIST.search(phrase) and not groups:
                listed = not private and not (DENY.search(s) or rel.NOT.search(s) or rel.RESTRICT.search(s))
                continue
            if len(groups) != 1 or not ROW_START.fullmatch(s[:groups[0].start]):
                listed = False
            for i, m in enumerate(groups):
                left = s[groups[i-1].end if i else 0:m.start]
                right = s[m.end:groups[i+1].start if i+1 < len(groups) else len(s)]
                if QUESTION.match(phrase) and phrase.endswith("?"):
                    yield from bind("question", m.units, "question")
                    continue
                if private or (OLD.search(left) and RETRACT.search(right) and
                               not re.search(r"\b(?:not|never|if|unless|might|may|could)\b", s, re.I)):
                    yield from bind("reject", m.units, "restricted" if private else "withdrawn")
                    continue
                if (len(groups) == 1 and not left.strip(" \t*•-") and phrase.endswith(":")
                        and (not right.strip(" \t:") or re.fullmatch(r"\s*\([^()]{1,180}\)\s*:\s*", right))):
                    heading = m.units
                if DENY.search(left+right) or rel.NOT.search(left+right) or rel.RESTRICT.search(left+right):
                    continue
                if ACTIVE.search(left) and not rel.RESTORED.search(left) and not rel.UNRELATED.search(right):
                    yield from bind("closed", m.units, "active")
                elif not rel.WEST_DOWN.search(right) and not RETRACT.search(s):
                    if listed and not re.search(r"\b(?:reserved|except|unavailable|outage|service only)\b", right, re.I):
                        yield from bind("use", m.units, "list")
                    elif PASSIVE.match(right) and not re.search(r"\b(?:was|were|whether|formerly|example|previously|used to)\b", left, re.I):
                        yield from bind("use", m.units, "passive")
            if not private and not lift_locations.NEGATIVE.search(s) and not re.search(
                    r"専用|搬入|業務|貨物|配達|運搬|控え|限り|ない|作業員|発電|自動車|充電", s):
                for match in EV.finditer(s):
                    lo, hi = match["first"], match["last"]
                    # Only adjacent IDs. Never expand inferred interiors of ranges.
                    if int(hi) == int(lo)+1 and int(lo) > 0:
                        for name in ("first", "last"):
                            yield Binding("use", match[name], offset+match.start(name), offset+match.end(name), "pair")
        # A status cell is interpreted only beside a single marked asset cell.
        if raw.count("|") == 1 and not private:
            asset, status = raw.split("|")
            items = mentions(asset, line.start())
            if (len(items) == 1 and not asset[:items[0].start].strip() and not asset[items[0].end:].strip()
                    and not DENY.search(status)):
                role = rel.classify(rel.signals("", status))
                if role in ("closure", "offer") and not rel.RESTRICT.search(status):
                    yield from bind("closed" if role == "closure" else role, items[0].units, "table")


def apply(text, data, record):
    if not re.search(r"elevator|lift|aufzug|fahrstuhl|エレベータ|[ＥE][ＶV]", text, re.I):
        return data
    value = rel.fold(text)
    findings = list(bindings(value))
    denied = [m.pair() for m in findings if m.role in ("reject", "closed", "question")]
    if denied:
        unasserted(data, denied)
        data["instruction_mentions"] = [q for q in data["instruction_mentions"] if (q["id"], q["span"]) not in denied]
        questions = [m.pair() for m in findings if m.role == "question"]
        data["affected"] = [q for q in data["affected"] if (q["id"], q["span"]) not in questions]
        if "closure_links" in data:
            data["closure_links"] = [p for p in data["closure_links"] if not any(p == q[1] for q in questions)]
        data["conflicts"] = []
    for m in findings:
        if m.role == "closed":
            record(data, *m.pair())
            if m.reason == "planned":
                data.setdefault("planned_status", []).append(m.pair()[1])
    # A model may have selected an obsolete occurrence while a later
    # independent command uses the same ID. Only reattach a positive command.
    if denied:
        rejected = {key for key, _ in denied}
        for mention, role, _, scope in rel.analyze(text):
            if role == "instruction" and not RETRACT.search(text[slice(*scope)]):
                for code, a, b in mention.units:
                    if code in rejected and (code, [a, b]) not in denied:
                        findings.append(Binding("use", code, a, b, "repeated"))
    for m in findings:
        if m.role not in ("offer", "use") or m.pair() in denied:
            continue
        if m.role == "offer" and not data["affected"]:
            continue
        if (data.get("work_windows") or data.get("work_windows_overlap") or data.get("lift_ranges")
                or any(q["span"] == [m.start, m.end] for k in ("staff", "goods", "warnings", "maintenance",
                                                           "excluded", "review_only") for q in data.get(k, []))
                or any(q["span"][0] <= m.start < q["span"][1] for q in data.get("purpose_limits", []))):
            continue
        suggest(data, [m.pair()])
        if m.role == "offer":
            data.setdefault("offered_units", []).append(m.code)
    if findings:
        data["model"].sort()
        for row in data["affected"]:
            record(data, row["id"], row["span"])
    if not PRIVATE.search(value) and not re.search(r"\b(?:unless|would|could|might|nur|ausschließlich)\b", value, re.I):
        lift_locations.apply(text, data, LOCATION)
    return data
