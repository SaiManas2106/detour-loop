"""Compare explicit English trip conditions. Never certify a route or change a saved citation."""
from dataclasses import dataclass
import re
import unicodedata

from semantic_review import Review, evaluate


def normal(text):
    text = unicodedata.normalize("NFKC", text).casefold().replace("’", "'")
    return " ".join(re.sub("[‑–—]", "-", text).split())


DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
DAY = r"(?:mon|tues?|wed(?:nes)?|thu(?:rs?)?|fri|sat(?:ur)?|sun)(?:day)?s?"
CLOCK = re.compile(r"(?<![\w:])(?:midnight|noon|(?:[01]?\d|2[0-3]):[0-5]\d(?:\s*[ap]\.?m\.?)?"
                   r"|(?:0?[1-9]|1[0-2])\s*[ap]\.?m\.?)(?![\w:])")


def minutes(clock):
    if clock in ("noon", "midnight"):
        return 720 if clock == "noon" else 0
    hour, _, rest = clock.replace(" ", "").replace(".", "").partition(":")
    period = re.search(r"[ap]", clock)
    h = int(re.match(r"\d+", hour)[0])
    if period:
        if not 1 <= h <= 12:
            return None
        h = h % 12 + (12 if period[0] == "p" else 0)
    return 60*h + (int(rest[:2]) if rest else 0)


def days(text):
    if re.search(r"\b(?:except|holidays?|excluding|unless)\b", text):
        return set()
    matches = list(re.finditer(r"\b" + DAY + r"\b", text))
    def number(m):
        return next(i for i, d in enumerate(DAYS) if d[:3] == m[0][:3])

    if len(matches) == 2:
        first, last = matches
        if text[first.end():last.start()].strip() in {"-", "through", "to", "thru"}:
            a, b = number(first), number(last)
            return {(a+i) % 7 for i in range((b-a) % 7+1)}
    result = {number(m) for m in matches}
    if re.search(r"\bweekdays?\b", text):
        result.update(range(5))
    if re.search(r"\bweekends?\b", text):
        result.update((5, 6))
    return result


def window(text, matches):
    """One explicit interval. Stop on multiple clauses or an ambiguous range."""
    if len(matches) not in (1, 2):
        return None
    values = [minutes(m[0]) for m in matches]
    if None in values:
        return None
    first = matches[0]
    prefix = text[:first.start()].strip()
    if len(matches) == 2:
        link = text[first.end():matches[1].start()].strip()
        if link not in {"-", "to", "until", "through", "and"} or (link == "and" and not prefix.endswith("between")):
            return None
        start, end = values
        # Do not infer the missing AM/PM in e.g. 7:00 to 9 pm.
        if bool(re.search("[ap]", first[0])) != bool(re.search("[ap]", matches[1][0])):
            if not any(m[0] in ("noon", "midnight") for m in matches):
                return None
        if start == end:
            return None
        return start, end, False, link == "through"
    edge = values[0]
    if re.search(r"\b(?:until|till|before|prior to|ends?(?: at)?|closes?(?: at)?)$", prefix):
        return 0, edge, False, False
    if re.search(r"\b(?:from|since|starting(?: at)?|beginning(?: at)?|opens?(?: at)?|at or after|on or after)$", prefix):
        return edge, 1440, False, False
    if re.search(r"\bafter$", prefix):
        return edge, 1440, True, False
    if re.search(r"\b(?:through|by|at or before)$", prefix):
        return 0, edge, False, True
    return None


def schedule(query, text):
    checks = {}
    if re.search(r"\b(?:except|unless|excluding|holiday|alternat(?:e|ing))\b", query+" "+text):
        return checks
    qdays, allowed = days(query), days(text)
    times = list(CLOCK.finditer(query))
    matches = list(CLOCK.finditer(text))
    interval = window(text, matches)
    if len(times) == 1 and interval and not re.search(
            r"\b(?:before|after|until|by|from|between)\s*$", query[:times[0].start()]):
        now = minutes(times[0][0])
        lo, hi, left_open, right_closed = interval
        if now is not None:
            inside = now > lo if left_open else now >= lo
            early = now <= hi if right_closed else now < hi
            if lo > hi and early:
                # The after-midnight portion belongs to the previous operating day.
                allowed = {(i+1) % 7 for i in allowed}
            checks["time window"] = (inside or early) if lo > hi else (inside and early)
    if interval and interval[0] > interval[1] and "time window" not in checks:
        return checks
    if len(qdays) == 1 and allowed and not (len(matches) > 1 and not interval):
        checks["day of service"] = bool(qdays & allowed)
    return checks


def tags(text, groups):
    return {k for k, pattern in groups.items() if re.search(r"\b(?:"+pattern+r")\b", text)}


FLOW = {
    "enter": r"entrances?|entry|enter(?:ing)?|way in|get(?:ting)? (?:in|into the station)|go into the station",
    "exit": r"exits?|leav(?:e|ing) the station|way out|get(?:ting)? out|out of the station|leaving for",
}
BEARING = {d: d+r"[ -]?bound" for d in ("east", "west", "north", "south", "in", "out")}
MODES = {
    "bus": r"buses|bus|coaches?|shuttles?|minibus(?:es)?|vans?",
    "train": r"trains?|railway|rail|metro|subway",
    "ferry": r"ferr(?:y|ies)|boats?|sailings?",
    "tram": r"trams?|streetcars?",
}
EQUIPMENT = {"lift": r"lifts?|elevators?", "ramp": r"ramps?", "stairs": r"stairs|steps",
             "escalator": r"escalators?"}
PERIODS = {"day": r"daytime|daylight|before dusk", "night": r"after dusk|after dark|at night|nighttime|evening"}
KIND = {"express": r"express|limited.stop", "local": r"local|all.stop"}
INCIDENT = {"delay": r"delays?|delayed|running late", "cancel": r"cancell?ed|cancell?ations?"}
SERVICE = re.compile(r"\b(?:route|line|bus|service|tram|train)\s*(?:no\.?\s*|#\s*)?([a-z]?\d{1,4}[a-z]?)\b(?!:\d)")
UNIT = re.compile(r"\b(?:elevator|lift)\s*(?:no\.?\s*|#\s*)?([a-z]?\d{1,4}[a-z]?)\b(?!:\d)")
LIMITED = re.compile(r"\b(?:(?:staff|employees?|crew|freight|goods|cargo|authorized personnel|permit holders?)[ -]only"
                     r"|(?:only for|reserved for|restricted to|only available to|only)\s+(?:the )?"
                     r"(?:staff|employees?|crew|freight|goods|cargo|authorized personnel|permit holders?)"
                     r"|no (?:public|passenger) access|not (?:for|available to) (?:passengers|the public))\b")
PUBLIC = r"\b(?:public|passengers?|visitors?|travell?ers?|riders?|step[ -]free|accessible|anyone)\b"
STAFF_QUERY = r"\b(?:staff|employees?|crew|freight|goods|cargo|permit|authori[sz]ed|badge|delivery)\b"
ROUTING = r"\b(?:which (?:public |passenger |accessible |step[ -]free )?(?:elevator|lift|way|route|entrance|exit|bus|train|door|platform|gate|ramp|path)|where (?:do|can|should|is)|how (?:do|can|should|would)|way (?:in|out)|need to|take me|looking for|directions?)\b"
POLICY = r"^(?:is|are|can|could|will|would|may|do|does|has|have|did|must|am)\b"
CLOSED = r"\b(?:out of (?:service|order)|unavailable|closed|shut|not working|cannot be used|inoperable)\b"
DENY = r"\b(?:not|never|cannot|can't|no longer|don't|do not|isn't|won't)\b"
# Find explicit endpoints only. "From 8 am" and "to buy" are not station names.
PLACE = re.compile(r"\b(from|to|towards?|for|into|leaving for|back to)\s+(?:the )?"
                   r"((?:platform|track|gate|bay|terminal|pier|berth)\s+[a-z]?\d+[a-z]?|"
                   r"(?:(?!(?:for|from|into|to|the|and|back|return|towards?)\b)[a-z][\w'-]* ){1,3}?(?:road|avenue|walk|street|square|park|plaza|lane|hall|court|"
                   r"market|station|pier|quay|gate|bridge|center|centre)|pier|market|airport|docks?|station|campus|hospital|downtown|terminal|harbou?r|museum|college|library)\b")


def endpoints(text):
    result = {}
    for match in PLACE.finditer(text):
        side = "from" if match[1] == "from" else "to"
        name = re.sub(r"^track ", "platform ", match[2])
        result.setdefault(name, set()).add(side)
    return result


def common_subject(q, t):
    if set(SERVICE.findall(q)) & set(SERVICE.findall(t)):
        return True
    for group in (MODES, EQUIPMENT):
        if tags(q, group) & tags(t, group):
            return True
    if (tags(q, FLOW) and tags(t, FLOW)) or (tags(q, BEARING) and tags(t, BEARING)):
        return True
    if endpoints(q).keys() & endpoints(t).keys():
        return True
    return any(re.search(r"\b"+x+r"\b", q) and re.search(r"\b"+x+r"\b", t)
               for x in ("voucher", "ticket", "pass", "office", "counter", "desk", "platform", "entrance"))


@dataclass(frozen=True)
class Fit:
    matches: frozenset
    conflicts: frozenset


def combined(text):
    return bool(re.search(r"\b(?:both|either|or vice versa|round[ -]trip|there and back|"
                          r"(?:which|what) (?:two|three|pair)|and (?:which|what|when|who|where|how|why))\b", text)
                or len(tags(text, FLOW)) > 1 or len(tags(text, BEARING)) > 1)


def routing_request(text):
    return bool(re.search(ROUTING, text) and not re.search(POLICY, text)
                and not re.search(r"\b(?:stopped|out of use|out of order|damaged|broken|closed|closure|"
                                  r"reopen|repair|fault|inspection|unavailable|outage|booking policy)\b", text))


def applicability(question, passage):
    q, t = normal(question), normal(passage)
    checks = {}
    # Do not interpret exceptions, branched instructions or multi-part FAQs as one instruction.
    if len(t) > 600 or re.search(r"\b(?:unless|except|however|whereas|otherwise|instead of|rather than|but|not only)\b|;", t):
        return Fit(frozenset(), frozenset())
    if combined(q) or re.search(r"\b(?:closure|outage|out of service|why|reopen)\b", q):
        return Fit(frozenset(), frozenset())
    focus = common_subject(q, t)

    def contrast(label, a, b):
        if len(a) == len(b) == 1:
            checks[label] = a == b

    for label, pattern in (("service ID", SERVICE), ("lift ID", UNIT)):
        contrast(label, set(pattern.findall(q)), set(pattern.findall(t)))
    if not re.search(r"\b(?:transfer|change|link|connect|cover|interchange|replac|substitute)\w*\b", q):
        contrast("service type", tags(q, MODES), tags(t, MODES))
    if focus:
        for label, group in (("travel direction", FLOW), ("bound direction", BEARING),
                             ("service pattern", KIND), ("disruption type", INCIDENT)):
            contrast(label, tags(q, group), tags(t, group))
        a, b = endpoints(q), endpoints(t)
        shared = [k for k in a.keys() & b.keys() if len(a[k]) == len(b[k]) == 1]
        if shared:
            checks["origin or destination"] = all(a[k] == b[k] for k in shared)
    routing = routing_request(q)
    is_closed = bool(re.search(CLOSED, t))
    if focus and not re.search(r"\b(?:closed|reopen|closure|shut|maintenance|opening times?)\b", q):
        if not is_closed and not re.search(r"\b(?:was|formerly|previously|used to|not|never|cannot|no service)\b", t):
            checks.update(schedule(q, t))
            contrast("part of day", tags(q, PERIODS), tags(t, PERIODS))
        elif routing and is_closed and not CLOCK.search(t) and not days(t) and not re.search(DENY, t):
            checks["availability"] = False
    if focus and routing:
        permit = r"\b(?:permit|pass|badge|key|reservation|booking)\b"
        if re.search(r"\b(?:without|no|don't have|do not have)\b.{0,18}"+permit, q):
            if re.search(r"\b(?:without|no)\b.{0,12}"+permit+r"|\bopen to everyone\b|\b"+permit+r" (?:is )?not required\b", t):
                checks["credential required"] = True
            elif re.search(r"(?:requires?|must (?:show|have)|only with) .{0,14}"+permit+r"|"+permit+r" (?:is )?(?:required|needed|mandatory)", t):
                checks["credential required"] = False

        staff = re.search(STAFF_QUERY, q) and not re.search(r"\b(?:without|no|don't have) (?:a |an )?(?:staff |employee )?(?:badge|permit)\b", q)
        if not staff and not re.search(r"\b(?:not|no longer) (?:for |restricted to |reserved for )?"
                                       r"(?:staff|employees?|crew|freight|goods|cargo)", t):
            if LIMITED.search(t):
                checks["passenger access"] = False
            elif re.search(PUBLIC, t) and not is_closed and not re.search(DENY, t):
                checks["passenger access"] = True
        for kind, word in EQUIPMENT.items():
            avoided = r"\b(?:without(?: using| taking| riding)?|avoid(?:ing)?|cannot use|can't use|unable to use|no) (?:the |an? )?(?:"+word+r")\b"
            if re.search(avoided, q) and kind in tags(t, EQUIPMENT):
                if re.search(avoided, t):
                    checks["excluded equipment"] = True
                elif re.search(r"\b(?:take|use|ride|via|using|board|follow|climb|by) (?:the |an? )?(?:"+word+r")\b", t):
                    checks["excluded equipment"] = False
        if re.search(r"\b(?:step[ -]free|wheelchair|power chair|mobility|accessible|without (?:steps|stairs))\b", q):
            if re.search(r"\b(?:stairs? only|steps? only|requires? (?:stairs|steps)|not (?:wheelchair )?accessible|"
                         r"no (?:wheelchair|step[ -]free) access|inaccessible)\b", t):
                checks["step-free access"] = False
            elif re.search(r"\b(?:wheelchair accessible|step[ -]free|level access|without steps|accessible entrance)\b", t):
                checks["step-free access"] = True
    return Fit(frozenset(k for k, ok in checks.items() if ok),
               frozenset(k for k, ok in checks.items() if not ok))


@dataclass(frozen=True)
class Scoped:
    original: Review
    visible: tuple
    prompts: tuple
    differences: dict
    compare: object
    preferred: object
    contextual: tuple


def target_present(question, text):
    # A passage about a ticket validator alone cannot identify a platform.
    q, t = normal(question), normal(text)
    for noun, target in (("platform|track", r"platforms?|tracks?"),
                         ("route|line", r"routes?|lines?|bus [a-z]?\d+"),
                         ("lift|elevator", EQUIPMENT["lift"]), ("gate", "gates?")):
        if re.search(r"\b(?:which|what) (?:bus |train |accessible |passenger |numbered )?(?:"+noun+r")s?\b", q):
            if not re.search(r"\b(?:"+target+r")\b", t):
                return False
    return True


def review(question, lines, prior):
    """Retain every source and warning. Additional comparisons require explicit evidence of fit."""
    if not prior.selected or not set(prior.visible) <= lines.keys():
        raise ValueError("Check current sources before applying conditions")
    fits = {k: applicability(question, text) for k, text in lines.items()}
    given = prior.selected + prior.expanded
    # When a detail is missing, a related passage cannot fill that gap. Show it as context only.
    original = prior.compare
    quiet = original is not None and (bool(prior.missing) or bool(fits[original].conflicts)
                                      or not target_present(question, lines[original]))
    compare = None if quiet else original
    preferred = None
    disputed = set().union(*(fits[k].conflicts for k in prior.selected))
    prompts = ()
    if disputed:
        # A visible pair can be useful together. Flag each difference in place without
        # asking for a second decision on an already covered condition.
        same_context = [k for k in given if not fits[k].conflicts and disputed.intersection(fits[k].matches)]
        if not same_context and all(fits[k].conflicts for k in prior.selected):
            prompts = tuple(sorted(disputed))
        if not prior.missing and not re.search(POLICY, normal(question)):
            candidates = [k for k, fit in fits.items() if not fit.conflicts and fit.matches & disputed
                          and target_present(question, lines[k])]
            # Require positive agreement on the disputed axis. Do not rank unknowns as matches.
            best = max((len(fits[k].matches & disputed) for k in candidates), default=0)
            winners = [k for k in candidates if len(fits[k].matches & disputed) == best]
            if len(winners) == 1:
                preferred = winners[0]
                if preferred not in given and compare is None:
                    compare = preferred
                elif preferred not in given and preferred != compare:
                    preferred = None
    # If every detail expansion is out of scope, retain the text but call out the gap.
    if prior.expanded and all(fits[k].conflicts for k in prior.expanded):
        prompts = tuple(sorted(set(prompts).union(*(fits[k].conflicts for k in prior.expanded))))
    visible = prior.visible
    if compare is not None and compare not in visible:
        visible += (compare,)
    differences = {k: tuple(sorted(fits[k].conflicts)) for k in visible if fits[k].conflicts}
    contextual = (original,) if original is not None and original != compare else ()
    return Scoped(prior, visible, prompts, differences, compare, preferred, contextual)


def challenge(query, selected, alternate, chosen_scores, other_scores):
    """Compare two proposals with the historical one-source warning and the same model scores.

    The missing-detail signal is computed on the proposed passage alone. A reviewer
    then sees both passages. No answer key or source position enters this decision.
    """
    from evidence_check import assess
    from semantic_review import preference
    scores = {"a": chosen_scores, "b": other_scores}
    active = {"a": selected, "b": alternate}
    old_detail = bool(assess(query, {"a": selected}, ["a"]).missing)
    old_compare = preference(chosen_scores, other_scores) == "second"
    scoped = review(query, active, evaluate(query, active, ["a"], scores))
    reason = bool(scoped.prompts)
    # If a detail also expanded the visible set, the original semantic preference
    # still counts unless it contradicts a condition or misses the requested target.
    prompt = old_compare and "b" not in scoped.differences and target_present(query, alternate)
    return old_detail or old_compare, old_detail or reason or prompt or scoped.compare == "b"
