"""Recheck factual constraints and routes, then look for complementary lines."""
from collections import Counter
import math
import re
from station_search import _plain, _features, _PAIR, _FACTS, _DETAILS, _WEAK

# A gate that closes each night differs from a gate currently closed.
_UNAVAILABLE = re.compile(
    r"\b(?:out of (?:service|order)|not (?:working|available|in service)|cannot be used|"
    r"closed|unavailable|under repair|broken|temporarily blocked|do not use|no longer serves?)\b")
_STATUS = re.compile(
    r"\b(?:closure|closed|repair\w*|outage|unavailable|interruption|fault|broken|"
    r"report|reason|cause\w*|reopen\w*|restriction\w*|maintenance|inspection)\b")
_ROUTE = re.compile(
    r"\b(?:use|take|route|arrival|boarding|board|exit|leave|enter|entrance|which lift|"
    r"which elevator|step free|accessible|way|reach|recommend|travel|go|from|to|get)\b")
_DOUBLE = re.compile(
    r"\b(?:both|each|two (?:legs|steps|services|ways|stages|routes|lines|directions|parts)|"
    r"before and after|there and back|one for|respectively|compare|separately)\b")
_ATTRIBUTES = (
    (r"bank cards?|debit|credit card", r"bank cards?|debit|credit card"),
    (r"deposit|collateral", r"deposit|collateral"),
    (r"delay\w*|late by", r"delay\w*|late by"),
    (r"cancel\w*", r"cancel\w*"),
    (r"cover\w* (?:the|a|an|my) (?:bus|train|ride|tram|coach)|valid (?:for|on)|honou?red",
     r"tickets?|vouchers?|passes|fare|valid|honou?red"),
    (r"charging|charger\w*|power outlet", r"charg\w*|power outlet"),
    (r"permission|permitted|allowed", r"allow\w*|permitted|must|may|can|only|prohibited"),
    (r"which (?:colou?r|colour coded)|what colou?r",
     r"red|blue|purple|yellow|orange|green|white|black|silver|gold|pink|gr[ae]y"),
)
# Extend the earlier support tests for relocated stops and rates per hour.
_EXTENSIONS = {
    r"pick up|pickup|where .* board": r"|moved|relocated|boards|departures",
    r"how often|frequency": r"|(?:once|twice|\d+ times) (?:an|per) hour",
}
_CHECKS = [(re.compile(r"\b(?:" + q + r")\b"),
            re.compile(r"\b(?:" + d + _EXTENSIONS.get(q, "") + r")\b"))
           for q, d in _FACTS + _ATTRIBUTES]
_ALIASES = (
    (r"boats?|ferries", "ferry"), (r"rail", "train"),
    (r"boarding ramps?|ramps?", "ramp"), (r"boards", "board"),
    (r"footbridge", "bridge"), (r"warning signal|alarm", "alarm"),
    (r"walk with (?:them|me|someone)|accompany (?:me|them|someone)", "escort"),
    (r"notes or coins|cash|banknotes", "cash"),
    (r"add money|put more credit|top up|reload", "reload"),
    (r"undamaged", "working"), (r"groups", "group"), (r"passes", "pass"),
    (r"vouchers", "voucher"), (r"paying again|pay twice", "payment"),
    (r"(?:without|avoid) paying again", "free"), (r"luggage|suitcases?|bags?", "baggage"),
    (r"board(?:ing)? area|stands?|berths?", "stop"),
    (r"bring|supply|provide", "supply"),
    (r"employees?|staff members?", "staff"),
    (r"departures?|departs?", "departure"),
)
_PHRASES = [(re.compile(r"\b(?:" + pat + r")\b"), word)
            for pat, word in sorted(_ALIASES, key=lambda x: -len(x[0]))]


def concepts(text):
    for pattern, word in _PHRASES:
        text = pattern.sub(word, text)
    tags = _features(text)
    if "ramp" in tags or "lift" in tags:
        tags.add("accessible")
    if "ticket office" in text or "ticket window" in text:
        tags.add("ticket office")
    return tags


def select(query, docs, hits):
    """Use only the returned text and rank. Never act on a suggestion."""
    keys = list(dict.fromkeys(r["id"] for r in hits))
    if not keys:
        return []
    if len({docs[k]["station"] for k in keys}) != 1:
        raise ValueError("Mixed station search")
    plain = _plain(query)
    route = bool(_ROUTE.search(plain) and not _STATUS.search(plain))
    text = {k: _plain(docs[k]["text"]) for k in keys}
    many = bool(_DOUBLE.search(plain))
    compound = many or bool(_PAIR.search(plain))
    if re.search(r"\b(?:between|directly|nonstop)\b", plain) and not many:
        compound = False
    wanted = concepts(plain)
    features = {k: concepts(t) for k, t in text.items()}
    freq = Counter(tag for tags in features.values() for tag in tags)
    relevant = wanted & freq.keys()
    hard = wanted & (_DETAILS | {"deposit", "baggage", "cash", "alarm"})
    hard.update(t for t in wanted if any(c.isdigit() for c in t))
    if not relevant or hard - relevant:
        return []
    if not compound and re.search(r"\b(?:between|which|use|by)\b", plain):
        hard |= wanted & {"toilet", "lift", "escalator", "gate", "ramp", "machine"}
    if "between" in plain.split() and not compound:
        hard |= wanted & {"platform", "entrance", "exit"}
    rules = [d for q, d in _CHECKS if q.search(plain)]

    weights = {t: (1 + math.log((len(keys) + 1) / (freq[t] + 1))) *
               (0.62 if t in _WEAK else 1.0) for t in relevant}

    def value(tags):
        return sum(weights[t] for t in sorted(tags))

    candidates = []
    for pos, k in enumerate(keys):
        if route and _UNAVAILABLE.search(text[k]):
            continue
        overlap = relevant & features[k]
        if not overlap and (not compound or pos > 1):
            continue
        support = {i for i, rule in enumerate(rules) if rule.search(text[k])}
        if not compound and (len(support) < len(rules) or not hard <= overlap):
            continue
        candidates.append((k, overlap, support, 3.2 / (pos + 1)))
    best, picks = -1, []
    for i, a in enumerate(candidates):
        for b in [None] + (candidates[i+1:] if compound else []):
            chunk = [a, b] if b else [a]
            shared = set.union(*(c[1] for c in chunk))
            if not shared or not hard <= shared or len(set.union(*(c[2] for c in chunk))) != len(rules):
                continue
            if len(shared) == 1 and shared <= _WEAK and not rules:
                continue
            if value(shared) < 0.53 * value(relevant):
                continue
            score = value(shared) + sum(c[3] for c in chunk)
            if b:
                common = features[a[0]] & features[b[0]]
                shared_codes = {t for t in common if any(v.isdigit() for v in t)}
                if re.search(r"\b(?:both|each) directions\b", plain) and hard and not hard <= common:
                    continue
                # A complementary line should add a requested concept, concern
                # the same named service or supply context for another clause.
                link = common - _WEAK - {"time", "extra time", "last", "payment"}
                independent = (a[1] - b[1] and b[1] - a[1])
                if not independent and not (link or (many and common)):
                    continue
                if not many and not common and (a[1] <= _WEAK or b[1] <= _WEAK):
                    continue
                if not (a[1] and b[1]) and not (link and (many or shared_codes)):
                    continue
                score += min(2, 0.45 * len(link)) + int(bool(shared_codes))
                score -= 0.3 if many else 2.1
            if score > best:
                best, picks = score, chunk
    return [dict(id=k, evidence=sorted(tags)) for k, tags, _, _ in picks]
