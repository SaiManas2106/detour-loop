"""Independent evidence from one question and one passage. Ranking never creates eligibility."""
import math
import re
from dataclasses import dataclass

from evidence_scope import normal
from passage_support import Decision, features, linear
from answer_gap import compact
from semantic_review import LIMIT

STOP = frozenset("""a an and are as at be been but by can could did do does for from get go has had have how
i if in into is it its like may me my of on or our please should so take that the their there these they this
to us want we what when where which who why will with would you your am about able need possible any""".split())
POLAR = re.compile(r"^(?:do|does|can|could|are|is|will|may|must|should|have|has|would|am|did)\b")
ANSWER = re.compile(r"^(?:yes|no|certainly|absolutely|unfortunately|of course|sorry|sure|definitely)\b")
NUMBER = re.compile(r"\d")
SHAPES = (
    (r"how much|cost|price|fare|fee|charge", r"[$£€¥]|\b(?:free|complimentary|cost|fee|rates?|fares?|charges?|prices?|varies|depends|included)\b"),
    (r"how long|what time|how early|how late|how far in advance|how often|when|hours?", r"\d|\b(?:before|after|advance|minutes?|hours?|daily|days?|always|prior|timetable|schedule)\b"),
    (r"where|location|address", r"\b(?:at|by|on|in|from|near|located|next|opposite|inside|outside|behind|between|visit|online)\b"),
    (r"why|reason", r"\b(?:to|so|because|since|due|ensure|allows?|requires?|order|prevent|safety|regulations?)\b"),
    (r"how many|how far|how heavy|how big|what size", r"\d|\b(?:one|two|three|four|five|none|no|unlimited|varies|depends|several)\b"),
)
FORMS = [(re.compile(r"\b(?:"+q+r")\b"), re.compile(t)) for q, t in SHAPES]
COLUMNS = ("bias", "qnli", "relevance", "span", "query share", "passage share", "phrase",
           "polar", "aligned reply", "unmatched reply", "matching form", "missing form",
           "short", "short polar", "numbers", "multiple", "agreement", "all negative")


def tokens(s):
    return [w.rstrip("s") for w in re.findall(r"[a-z0-9]+", s) if len(w) > 1 and w not in STOP]


def vector(question, text, base):
    q, t = normal(question), normal(text)
    qt, tt = tokens(q), tokens(t)
    common = len(set(qt) & set(tt))
    overlap = set(zip(qt, qt[1:])) & set(zip(tt, tt[1:]))
    polar, reply = bool(POLAR.search(q)), bool(ANSWER.search(t))
    matches = [bool(b.search(t)) for a, b in FORMS if a.search(q)]
    short = len(t.split()) <= 12
    return [*base, round(common/max(1, len(set(qt))), 5), round(common/max(1, len(set(tt))), 5),
            int(bool(overlap)), int(polar), int(polar and reply), int(reply and not polar),
            int(any(matches)), int(False in matches), int(short), int(short and polar),
            int(bool(NUMBER.search(t))), int(question.count("?") > 1),
            int(min(base[1:]) > 0), int(max(base[1:]) < 0)]

# Regularized coefficients from tools/fit_single.py. A model margin is not a probability.
WEIGHTS = (1.13581169, 0.93947596, 1.09479346, 0.55418592, -1.42059897, -0.64869434,
           -0.08094895, -0.48631855, 0.3800846, -1.02240637, 0.03272099, -0.13249855,
           0.37226073, 0.58174669, -0.12829189, -0.2307255, -0.19515795, 0.0058163)
STRONG = math.log(9)


@dataclass(frozen=True)
class Evidence:
    status: str
    support: float
    check: float


def verify(question, text, scores, span, check):
    """No other passage, rank, site name, key, selection or history is available here."""
    if any(not isinstance(s, str) or not s.strip() for s in (question, text)):
        raise ValueError("Missing question or passage")
    if type(check) not in (int, float) or not math.isfinite(check):
        raise ValueError("Invalid independent check")
    x = vector(question, text, features(scores, span))
    support = linear(x, WEIGHTS)
    if support < 0 and check <= -STRONG and not x[COLUMNS.index("aligned reply")]:
        status = "weak"
    elif support >= math.log(3) and check >= STRONG:
        status = "corroborated"
    else:
        status = "unresolved"
    return Evidence(status, support, check)


def inspect(question, lines, scores, spans, checks):
    """Never promote a runner-up. Any retained suggestion still requires an editor."""
    if not 1 <= len(lines) <= LIMIT or any(x.keys() != lines.keys() for x in (scores, spans, checks)):
        raise ValueError("One complete set of scores per current passage is required")
    evidence = {k: verify(question, text, scores[k], spans[k], checks[k]) for k, text in lines.items()}
    old = compact(question, lines, scores, spans) if len(lines) >= 2 else Decision("abstain", basis="single")
    if old.status == "ask":
        return old, evidence
    if all(v.status == "weak" for v in evidence.values()):
        return Decision("ask", basis="independently_weak"), evidence
    if old.status == "inspect" and evidence[old.line].status == "weak":
        return Decision("abstain", basis="failed_alone"), evidence
    return old, evidence
