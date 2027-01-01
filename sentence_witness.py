"""Locate support in the text, including indirect evidence. Never approve travel or a citation."""
from dataclasses import dataclass
import re

from complete_answer import decide as baseline, mismatch
from evidence_scope import normal
from fact_evidence import fragments, matches, request
from passage_support import Decision, applicable

# Shared transport concepts. Do not equate purchase with possession, or entry with exit.
GROUPS = (
    "elevator lift", "boat ferry vessel",
    "purchase buy sell sale sold", "payment pay paid", "baggage bag luggage suitcase",
    "exit outbound", "arrival arrive", "enter entry entrance inbound", "allow allowed permit permission",
    "reserve reservation book booking", "hire rent rental", "refund reimbursement",
    "child kid children", "boarding board embark", "connect connection", "bike bicycle cycle",
    "travel trip ride journey", "wheelchair wheelchairs", "help assist assistance", "price cost charge fee fare",
    "commentary narration", "ramp incline", "closing close shut", "start begin opening open",
    "change amend amendment", "vehicle car", "bring take carry", "cancel cancellation",
    "infant baby", "pet animal", "pram stroller buggy pushchair", "toilet restroom bathroom",
)
STOP = set("""a an the do does did have had has how who what where when which why with is are am can could
will would may might any anyone i my me we us you your passenger passengers user users use using used
their there this these that those station get go give want need please tell let for from into to in on at
it if as than by and or of along out off without only then more about some must should be so also make
available service services just during our around find after before absolutely yes no possible
exact specific way would like allow allowed need know see given information take other""".split())


def stem(word):
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3]+"y"
    if len(word) > 4 and word.endswith("s") and not word.endswith(("ss", "us")):
        return word[:-1]
    return word


FAMILY = {stem(w): group.split()[0] for group in GROUPS for w in group.split()}


def anchors(text):
    return {FAMILY.get(stem(w), stem(w)) for w in re.findall(r"[a-z0-9]+", normal(text))
            if w not in STOP and len(w) > 1}


def pattern(source):
    return re.compile(r"\b(?:"+source+r")\b")


POLAR = pattern("is|are|can|may|does|do|could|will|would|must|has|have|should|am")
RULE = pattern(r"only|must|cannot|can|may|not|never|require\w*|permitted|need\w*|should|"
               r"include\w*|available|allow\w*|reserve\w*|depend\w*|prohibited|free|accept\w*|provide\w*")
ACTION = pattern(r"select|send|choose|submit|show|present|follow|use|ask|contact|visit|"
                 r"request|make|complete|fill|bring|take|leave|enter|call|press|scan|go|wait|see")
DETAIL = pattern(r"operat\w*|serv\w*|deliver\w*|offer\w*|equipped|open\w*|clos\w*|runs?|"
                 r"sold|sells?|costs?|depart\w*|leaves?|board\w*|issued?|located|available|"
                 r"provid\w*|start\w*|valid|every|daily|between|until|from")
MONEY = re.compile(r"[$£€¥]|\b(?:cost\w*|fare\w*|charg\w*|price\w*|pay\w*|free|complimentary|"
                   r"paid|waiv\w*|discount\w*|include\w*|dollars?|pounds?|euros?)\b")
PROPERTIES = (
    (pattern("how often|frequency|how frequently"), pattern(r"hourly|daily|weekly|every|times?|"
         r"each|twice|once|per|intervals?|frequency|frequent\w*|minutes?|hours?|regular\w*|schedule\w*")),
    (pattern("how much|what price|what is the cost"), MONEY),
    (pattern(r"how many"), pattern(r"\d+|one|two|three|four|five|six|seven|eight|nine|ten|none|"
                                   r"several|unlimited|any|no|single|depend\w*|limit\w*")),
    (pattern("how long|what time|how early|how late|when"), pattern(
        r"\d+|midnight|noon|\w*day\w*|months?|years?|hours?|minutes?|weeks?|during|"
        r"once|before|after|until|when|while|always|never|advance|morning|evening|night|depend\w*")),
)
DISTINCT = (
    (pattern(r"buy\w*|purchas\w*|sell\w*"), pattern(r"buy\w*|purchas\w*|sell\w*|sales?|sold|"
          r"shop|order\w*|pay\w*|counter|kiosk|machine|vend\w*|cash|card|free|complimentary")),
    (pattern("store|storage|stow|locker"), pattern(r"stor\w*|stow\w*|locker\w*|rack\w*|"
          r"compartment\w*|boot|trunk|under|overhead|bay|space")),
    (pattern("wheelchairs?|step-free|mobility|accessible|accessibility"),
     pattern(r"wheelchairs?|step-free|mobility|accessib\w*|ramp\w*|stairs?|steps?|lift\w*|elevators?|disabled")),
)


@dataclass(frozen=True)
class Witness:
    kind: str
    span: tuple = ()
    shared: int = 0


def locate(question, passage):
    """Character offsets always address the unmodified source, even after Unicode folding."""
    q, t = normal(question), normal(passage)
    focus, polar = anchors(q), bool(POLAR.match(q))
    defect = mismatch(question, passage)
    if defect:
        return Witness(defect)
    if (not re.search(r"\b(?:prohibited|forbidden|not permitted|not allowed|never|unavailable|cannot)\b", t)
            and any(want.search(q) and not actual.search(t) for want, actual in PROPERTIES)):
        return Witness("missing_value")
    if any(want.search(q) and not actual.search(t) for want, actual in DISTINCT):
        return Witness("missing_property")
    choices = []
    for a, b in fragments(passage):
        line = normal(passage[a:b])
        shared = focus & anchors(line)
        if not shared:
            continue
        if polar and (RULE.search(line) or ACTION.match(line) or DETAIL.search(line)):
            kind = "implied_rule" if RULE.search(line) else "implied_use"
        elif not polar and matches(request(q), line):
            kind = "detail"
        else:
            continue
        choices.append(Witness(kind, (a, b), len(shared)))
    if choices:
        return max(choices, key=lambda x: x.shared)
    return Witness("unanchored" if focus and focus.isdisjoint(anchors(t)) else "review_context")


def compare(question, lines, signals, labels):
    """Use absolute evidence to check prior suggestions and recover unique corroborated implications."""
    old = baseline(question, lines, signals, labels)[1]
    support = {k: locate(question, t) for k, t in lines.items()}
    scores, spans, checks, topics = signals

    def weak(k):
        kind = support[k].kind
        if kind in ("missing_value", "missing_property", "count_without_names", "time_without_distance"):
            return labels[k] not in ("answer", "indirect") and min(checks[k], *scores[k]) < 0
        return (kind == "unanchored" and labels[k] == "unrelated" and
                scores[k][1] < 0 and checks[k] <= 0 and topics[k] < .65)

    new = old
    if old.line is not None and weak(old.line):
        if all(weak(k) or (labels[k] == "unrelated" and max(*scores[k], checks[k]) < 0)
               for k in lines):
            new = Decision("ask", basis="missing_witness")
        else:
            new = Decision("abstain", basis="check_witness")
    # Do not infer the sufficiency of a condition from a related, differently scoped rule.
    qualified = pattern("without|unless|except|instead|if|before|after|not|never").search(normal(question))
    if new.line is None and not qualified and question.count("?") <= 1:
        candidates = []
        for k, info in support.items():
            if not info.span or not applicable(question, lines[k]) or weak(k):
                continue
            votes = [scores[k][0] > 0, scores[k][1] > 0, checks[k] > 0, spans[k] > 0, topics[k] >= .65]
            a, b = info.span
            clause = normal(lines[k][a:b])
            rivals = [j for j in lines if j != k]
            clear = all((scores[k][1] > scores[j][1] and topics[k] > topics[j])
                        or weak(j) for j in rivals)
            # Implicit availability via actual provision, or an explicit restriction
            # tied to both the activity and the object under discussion.
            exclusive = all(anchors(question).isdisjoint(anchors(lines[j])) or weak(j) for j in rivals)
            restrictive = (info.shared >= 2 and
                           pattern(r"requir\w*|only|prohibited|must|cannot|never").search(clause))
            provision = (info.kind == "implied_use" and len(anchors(question)) <= 2 and
                         pattern(r"deliver\w*|availabl\w*|provid\w*|offer\w*|serv\w*").search(clause))
            strong = sum(votes) >= 3 and clear and (len(anchors(question)) == info.shared or info.shared >= 2)
            if info.kind.startswith("implied") and (strong or (
                    exclusive and topics[k] >= .6 and (restrictive or provision))):
                candidates.append(k)
        if len(candidates) == 1:
            new = Decision("inspect", candidates[0], "supported_implication")
    return old, new, support
