"""Recover explicit lift instructions and link an access cue to its own passage."""
import re

import clause_reader as cr
import entry_review
from passenger_scope import access

# Require a printed floor destination as well as a travel verb. A lone
# numbered heading is often an inventory entry or a description of a fault.
FLOOR = (r"(?:to (?:the )?(?:\d{1,3}(?:st|nd|rd|th)|first|second|third|fourth|fifth|"
         r"sixth|seventh|eighth|ninth|tenth|ground|main|lower|upper) (?:floor|level)|"
         r"to (?:floor|level) \d{1,3})\b")
RIDE = r"\b(?:take|use|ride|board) (?:the )?(?:passenger )?(?:elevator|lift)"
PAREN = re.compile(rf"\(\s*{RIDE} #?(?P<id>{cr.UNIT}) (?:up |down )?{FLOOR}\s*\.?\s*\)", re.I)
LABEL = re.compile(rf"^[ \t]*[•●*\-]?[ \t]*(?:lift|elevator) #?(?P<id>{cr.UNIT})\s*:\s*", re.I)
ACTION = re.compile(rf"{RIDE} (?:up |down )?{FLOOR}", re.I)
BLOCK = re.compile(
    r"\b(?:no|never|not|don['’]t|cannot|avoid|except|unless|if|when|only|instead|wrong|old|"
    r"example|ignore|previous\w*|cancel\w*|disregard|staff|employee\w*|personnel|maintenance|"
    r"goods|service|deliver\w*|cargo|loading|freight|construction|closed|closure|"
    r"repair\w*|broken|unavailable|outage|offline|unauthorized|prohibited)\b", re.I)
NEED = re.compile(
    r"\b(?:if|when|for (?:people|passengers|visitors|customers|riders))\s+"
    r"(?:(?:you|they|who|anyone)\s+)?(?:(?:need\w*|require\w*)\s+(?:an? |the )?"
    r"(?:lift|elevator|step[- ]free access|wheelchair access|assistance)|"
    r"(?:an? |the )?(?:lift|elevator|step[- ]free access|wheelchair access|assistance) "
    r"(?:is )?(?:required|needed))\b", re.I)
ORIGIN = re.compile(
    r"\b(?:from|via|entering (?:by|through|at)|starting at|arriving at)\s+(?:the\s+)?"
    r"(?:[\w'-]+\s+){0,3}?(?:entrance|gate|parking lot|car park|garage|parking ramp|"
    r"bus stop|taxi rank|(?:upper|lower|street|platform) level)\b", re.I)
MODE = re.compile(r"(?:^|[–—:\-]\s*)(?:driving|by car|on foot|walking|by (?:bus|tram|train|taxi))"
                  r"(?:\s*[,/]\s*(?:walking|driving|bus\w*|taxi|drop[ -]?off|transit)\b.*)?\s*:?\s*$", re.I)
PUBLIC_ACTION = re.compile(r"\b(?:take|ride|use|board|enter)\s+(?:the\s+)?"
                           r"(?:(?:garage|passenger)\s+)?(?:elevator|lift)s?\b", re.I)


def recover(value, result):
    if BLOCK.search(value):
        return
    blocked = {r["id"] for role in ("affected", "staff", "goods", "maintenance", "excluded", "warnings")
               for r in result.get(role, []) if "id" in r}
    labels = []
    matches = []
    for line in re.finditer(r"[^\r\n]+", value):
        if "|" in line[0] or "?" in line[0]:
            continue
        hits = list(PAREN.finditer(value, *line.span()))
        if hits and len(hits) == 1 and len(list(cr.NOUN.finditer(line[0]))) == 1:
            matches.append(hits[0].span("id"))
        label = LABEL.match(line[0])
        if label:
            rest = line[0][label.end():]
            # Do not let an instruction for a second numbered unit bind to the heading.
            if not cr.PREFIX.search(rest) and len(list(ACTION.finditer(rest))) == 1:
                labels.append(access.absolute(line.start(), label.span("id")))
    # An isolated lift heading is ambiguous. Require parallel guided routes.
    if len({access.key(value[a:b]) for a, b in labels}) >= 2:
        matches.extend(labels)
    for a, b in matches:
        code = access.key(value[a:b])
        if code in blocked or result["evidence"].get(code) != [a, b]:
            continue
        cr.emit(result, None, [(code, [a, b])], "ride", [a, b], False)
        if code in result["model"] and "status_limits" in result:
            result["status_limits"] = [s for s in result["status_limits"] if not s[0] <= a < b <= s[1]]


def conditions(value, result):
    """Keep provenance for human review, never guess a route assignment."""
    pending = None
    for line in re.finditer(r"[^\n]*\n|[^\n]+$", value):
        body = line[0].strip()
        heading = NEED.fullmatch(body.rstrip(":")) or MODE.search(body)
        start = line.start() + len(line[0]) - len(line[0].lstrip())
        if heading:
            pending = start + heading.start()
            continue
        if not body or "|" in body or "?" in body:
            pending = None
            continue
        for sentence in re.finditer(r"[^.!?;\n]+[.!?;]?", body):
            clause = sentence[0]
            cue = NEED.search(clause) or ORIGIN.search(clause)
            if not (cue or pending is not None):
                continue
            action = PUBLIC_ACTION.search(clause)
            left = start + sentence.start()
            right = start + sentence.end()
            if cue and (not action or cue.start() < action.start()) and pending is None:
                pending = left + cue.start()
            if pending is None:
                continue
            if action:
                ids = [k for k in result["model"] if left + action.end() <= result["evidence"][k][0] < right]
                if ids and not any(a <= left + action.start() < b for a, b in result["condition_spans"]):
                    multiple = ORIGIN.search(clause, action.end()) or NEED.search(clause, action.end())
                    access.guard(result, [pending, right], [] if multiple else sorted(ids))
                pending = None
            elif cr.NOUN.search(clause) or right - pending > 200 or clause.endswith(";"):
                pending = None
        pending = None


def apply(text, result):
    value = text.translate(cr.WIDE)
    recover(value, result)
    result = entry_review.editorial_screen(text, result)
    if result["model"]:
        conditions(value, result)
    result["model"].sort()
    result["condition_spans"].sort()
    return result


# Post-study checks. Restrict unquoted text to an explicit wayfinding
# phrase with a printed code. A sign directing someone to a lift is valid.
SIGN = re.compile(
    r"""\b(?:signs?|signage|placard|label)[ \t]+(?:(?:for|marked|reading|saying|labelled|labeled)[ \t]+)?"""
    r"""(?:"(?P<plain>[^"\n]{1,100})"|“(?P<curly>[^”\n]{1,100})”|‘(?P<single>[^’\n]{1,100})’"""
    r"""|(?:access to|exit to|entrance to)[ \t]+(?P<code>[a-z]{1,4}\d{1,5}(?:[-–][a-z]{1,4}\d{1,5})?)"""
    r"""(?![\w/–-]))""", re.I)
TOKEN = (r"(?:(?:valid|active) )?(?:swipe access|(?:key|access|swipe|security|entry)[ \t]*card|"
         r"(?:staff |security |access )?(?:pass|badge|fob))(?: access)?")
REQUIRED = rf"{TOKEN}[ \t]+(?:is[ \t]+)?(?:required|needed|mandatory)"
CREDENTIAL = re.compile(rf"\([ \t]*{REQUIRED}[ \t]*[.!]?[ \t]*\)", re.I)
FOLLOWING = re.compile(
    rf"[.!][ \t]+(?:(?:an? )?{REQUIRED} to (?:access|operate|use|ride|board|take) this (?:lift|elevator)"
    rf"|this (?:lift|elevator) requires (?:an? )?{TOKEN})[ \t]*(?=[.!]|\r?\n|$)", re.I)
WAIVED = re.compile(
    rf"[ \t]*{RIDE} #?{cr.UNIT} {FLOOR}[ \t]+"
    rf"(?P<waiver>\([ \t]*no {REQUIRED}[ \t]*\))[ \t]*[.!]?[ \t]*", re.I)


def reading_context(text):
    """Keep offsets. A standalone waiver negates the credential, never the ride."""
    hit = WAIVED.fullmatch(text.translate(cr.WIDE))
    if not hit:
        return text
    a, b = hit.span("waiver")
    return text[:a] + " " * (b - a) + text[b:]


def verify_context(text, result):
    value = text.translate(cr.WIDE)
    for sign in SIGN.finditer(value):
        if cr.NOUN.search(sign[0]):
            continue
        left, right = sign.span(sign.lastgroup)
        for key in result["model"][:]:
            a, b = result["evidence"][key]
            if left <= a < b <= right:
                result["model"].remove(key)
                result.setdefault("review_only", []).append(
                    dict(id=key, reason="sign", span=[a, b], proposal=[a, b], context=list(sign.span())))
    for match in (*CREDENTIAL.finditer(value), *FOLLOWING.finditer(value)):
        # A nearby credential can govern the destination rather than the
        # equipment. Hold the sentence so the editor can check the distinction.
        start = max(value.rfind(ch, 0, match.start()) for ch in ".!?;\n") + 1
        clause = value[start:match.start()]
        actions = list(PUBLIC_ACTION.finditer(clause))
        if len(actions) != 1 or len(clause) > 240:
            continue
        if match.re is FOLLOWING and len(list(cr.NOUN.finditer(clause))) != 1:
            continue
        pos = start + actions[0].start()
        ids = [k for k in result["model"] if pos <= result["evidence"][k][0] < match.start()]
        if match.re is FOLLOWING and len(ids) != 1:
            continue
        if ids and not any(a <= pos and match.end() <= b for a, b in result["condition_spans"]):
            access.guard(result, [pos, match.end()], sorted(ids))
    result["condition_spans"].sort()
    return result
