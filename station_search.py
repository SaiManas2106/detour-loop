"""Shortlist inspection leads. Never treat ranking as evidence of service."""
from collections import Counter
import math
import re
from draft_match import _terms

# Normalize both sides. Retain the identity of numbered assets, stop letters
# and place names. Word overlap alone can confuse pickup with drop-off.
_GROUPS = {
    "accessible": r"without (?:using )?(?:the )?(?:steps|stairs)|avoid (?:the )?(?:steps|stairs)|step free",
    "board": r"pick(?:s|ing)? up|pickups?|get(?:ting)? on(?:to)?|catch(?:ing)?|board(?:ing)?",
    "alight": r"drop(?:s|ping)?(?: off)?|alight(?:ing)?|get(?:ting)? off",
    "bus": r"shuttles?|replacement bus(?:es)?|buses",
    "entrance": r"(?:come|coming) into|enter(?:ing)?|arrivals?",
    "exit": r"(?:leave|leaving)(?! (?:at|from|before|after))|way out",
    "staff": r"(?:station )?attendants?|employees?|staff members?|agents?",
    "boundary": r"fare gates?|ticket barriers?|turnstiles?",
    "gate": r"gates?",
    "window": r"(?:ticket )?counter|ticket window",
    "open": r"unlock(?:ing|s)?|opens?|opening",
    "close": r"close[ds]?|closing|shuts?",
    "last": r"final",
    "stop": r"stops?|bays?",
    "skip": r"miss(?:es)?|skip(?:s|ping)?|bypass(?:es)?",
    "walk": r"on foot|walking",
    "free": r"without (?:paying|charge)(?: again)?|no extra (?:charge|cost)|free of charge",
    "price": r"how much(?! (?:longer|time))|prices?|fees?|costs?|dollars?|pounds?|euros?",
    "broken": r"out of service|faults?|failed|stopped working|not working|malfunction(?:ing)?",
    "repair": r"repairs?|fix(?:ed|ing)?",
    "toilet": r"restrooms?|toilets?|washrooms?",
    "return": r"(?:ride|way|trip) back|return(?:ing|s)?",
    "bike": r"bicycles?|bikes?|cycles?",
    "wheelchair": r"wheelchairs?",
    "minute": r"minutes?|mins?",
}
_REPLACE = [(name, re.compile(r"\b(?:" + pat + r")\b")) for name, pat in _GROUPS.items()]
_GENERIC = set("""note notes lines line sentence sentences access area point number location trip
person two details available known advice says written included asked given indicates useful
provide route include applies avoid regular editorial editor identify list specific detail goes
determine make requests request user author update issue case main tool place beside near""".split())
_WEAK = set("accessible bus fare lift platform board stop entrance exit train street payment gate help".split())
_DIGITS = "zero one two three four five six seven eight nine ten eleven twelve".split()


def _plain(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.casefold()))


def _features(text):
    plain = _plain(text)
    for term, pattern in _REPLACE:
        plain = pattern.sub(term, plain)
    plain = re.sub(r"\b((?:mon|tues|wednes|thurs|fri|satur|sun)day)s\b", r"\1", plain)
    terms = _terms(plain, query=True) - _GENERIC
    codes = set(re.findall(r"\b(?:[a-z]{1,4}\d+[a-z]?|\d+[a-z])\b", plain))
    terms.update(codes)
    for code in codes:
        terms.difference_update(re.findall(r"[a-z]+|\d+", code))
    terms.update(re.findall(r"\b(?:stop|lift|gate|platform|exit|entrance) ([a-z])\b", plain))
    terms.update(str(_DIGITS.index(t)) for t in plain.split() if t in _DIGITS[3:])
    if "boundary" in terms:
        terms.add("gate")
    terms.update(set(plain.split()) & _GROUPS.keys())
    return terms


# Apply checks per line so a fact about a different asset cannot leak over.
_FACTS = (
    (r"how much(?! (?:longer|time))|price|costs?|fee|charge|rates?",
     r"costs?|price|fees?|dollars?|pounds?|euros?|cents?|free of charge|no charge|no extra charge|\d+ (?:usd|gbp)"),
    (r"how (?:many minutes|long|much longer|far)|duration|walking time|distance",
     r"minutes?|mins?|hours?|seconds?|metres?|meters?|miles?|feet"),
    (r"when|what time|which time|hours|opening time|closing time|midnight|tonight|overnight|until what",
     r"am|pm|noon|midnight|hours?|overnight|monday|tuesday|wednesday|thursday|friday|saturday|sunday|\d{1,2} \d{2}"),
    (r"reopen\w*|resum\w*|restor\w*|back in (?:use|service)|return to (?:its |the )?(?:usual|regular|normal)",
     r"reopen\w*|resum\w*|restor\w*|back in (?:use|service)|return\w*"),
    (r"date|which day|what day", r"days?|monday|tuesday|wednesday|thursday|friday|saturday|sunday|\d{1,2} \d{1,2}"),
    (r"width|how wide|height|how tall|clearance|weight|size|dimensions",
     r"width|height|clearance|inches|feet|cm|metres?|meters?|kg|weight|dimension\w*"),
    (r"how many|capacity|fit|room for|accommodate", r"capacity|room for|fit|accommodate|\d+ (?:people|passengers|wheelchairs|minutes|hours)"),
    (r"how often|frequency", r"every|frequen\w*|hourly"),
    (r"pick up|pickup|where .* board", r"pick up|pickup|board|catch|departs?|stops?|leave[sd]? from|take"),
    (r"drop off|alight", r"drop\w*|alight\w*|get off"),
    (r"replace\w*", r"replace\w*"),
    (r"nearest|closest|shortest", r"nearest|closest|shortest|metres?|meters?|feet|miles?"),
)
_CHECKS = [(re.compile(r"\b(?:" + q + r")\b"), re.compile(r"\b(?:" + d + r")\b"))
           for q, d in _FACTS]
_DETAILS = set("""weekdays weekends sunday monday tuesday wednesday thursday friday saturday
overnight midnight last first free paid unpaid wallet cash contactless coins credit debit
refund booking reservations phone contact email pets dogs luggage bicycles stroller bike
airport temporary toilet wheelchair escalator staffed northbound westbound eastbound southbound""".split())
_PAIR = re.compile(r"\b(?:both|each|two (?:directions|steps|lines|parts|stops|stages|routes|legs)|"
                   r"there and back|as well as|and (?:where|which|who|how|what|when|the|that|one|another|then)|"
                   r"compare|separate|respectively|versus)\b")


def select(query, docs, hits):
    """Propose up to two lines from a single station, with shared concepts."""
    order = list(dict.fromkeys(h["id"] for h in hits))
    if not order:
        return []
    if len({docs[key]["station"] for key in order}) != 1:
        raise ValueError("Select within one station")
    text = {key: docs[key]["text"] for key in order}
    plain = _plain(query)
    asked = _features(query)
    multiple = bool(_PAIR.search(plain))
    # A single connection between two places needs one line naming both.
    if re.search(r"\b(?:between|directly|nonstop)\b", plain) and "both" not in plain:
        multiple = False
    shared_code = bool(re.search(r"\b(?:both|each|either|two) (?:ways|directions|sides)\b", plain))
    feats = {key: _features(line) for key, line in text.items()}
    freq = Counter(t for terms in feats.values() for t in terms)
    detail = asked & _DETAILS
    anchors = {t for t in asked if any(c.isdigit() for c in t)}
    terms = asked & freq.keys()
    if not terms or (anchors | detail) - terms:
        return []
    required = [d for q, d in _CHECKS if q.search(plain)]
    if not multiple and re.search(r"\b(?:between|from|to|by|use|which|what)\b", plain):
        anchors |= asked & {"lift", "toilet", "escalator", "gate", "ramp", "bus", "platform",
                            "northbound", "westbound", "eastbound", "southbound", "last", "first"}
    # A numerical detail that exists only elsewhere in the station cannot
    # rescue a match on just a shared word such as 'bus'.
    weight = {t: (1 + math.log((len(order) + 1) / (freq[t] + 1))) *
              (0.65 if t in _WEAK else 1.0) for t in terms}

    def value(tags):
        return sum(weight[t] for t in sorted(tags))

    candidates = []
    for pos, key in enumerate(order):
        overlap = feats[key] & terms
        line = _plain(text[key])
        if not overlap or ((not multiple or shared_code) and not anchors <= overlap):
            continue
        if not all(rule.search(line) for rule in required):
            continue
        score = value(overlap) + 2.4 / (1 + pos)
        candidates.append((score, key, overlap))
    if not candidates:
        return []
    candidates.sort(key=lambda c: -c[0])
    first = candidates[0]
    picks = [first]
    if multiple:
        # Prefer a second line adding distinct information. Opposite
        # directions may require two rows with identical query terms.
        same = re.search(r"\b(?:both|each|two|directions|there and back)\b", plain)
        possible = [c for c in candidates[1:] if c[2] - first[2] or (same and first[2] <= c[2])
                    or (shared_code and anchors and anchors <= c[2])]
        if possible:
            other = max(possible, key=lambda c: c[0] + value(c[2] - first[2]))
            if (other[2] - first[2] and first[2] - other[2]) or (same and first[2] <= other[2]) or (shared_code and anchors):
                picks.append(other)
    covered = set().union(*(c[2] for c in picks))
    if not anchors <= covered or value(covered) < 0.53 * value(terms):
        return []
    if len(covered) == 1 and covered <= _WEAK and not required:
        return []
    return [{"id": key, "evidence": sorted(tags)} for _, key, tags in picks]
