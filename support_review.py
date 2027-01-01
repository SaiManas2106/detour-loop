"""Ask an editor to verify support when three local scores and the subject all disagree."""
from dataclasses import replace
import math
import re

from detail_review import review as baseline
from evidence_check import Check
from request_review import SPLIT
from evidence_scope import normal
from semantic_review import MARGIN, pair

# Passenger, product, facility and action families. The answer can use a synonym.
SUBJECTS = {
    "children": r"child\w*|kids?|infants?|bab(?:y|ies)|minors?|teen\w*|juniors?|youth\w*|unaccompanied|under \d+",
    "students": r"students?|school\w*|pupils?|college|university|campus",
    "senior passengers": r"senior\w*|pensioners?|older adults?|retire\w*|elderly|age[ds]? (?:6|7)\d",
    "group travel": r"groups?|parties|party of|charter\w*",
    "accessibility": r"accessib\w*|step[ -]?free|wheelchair\w*|disab\w*|mobility|accessible|ramps?|assistance|lifts?|elevators?|impair\w*",
    "companions": r"carers?|assistants?|attendants?|companions?|caregivers?",
    "animals": r"pets?|dogs?|cats?|animals?|leash\w*|kennels?",
    "cycles": r"bicycles?|bikes?|cycl(?:e|es|ing|ists?)|e[ -]?bikes?",
    "vehicles": r"cars?|automobiles?|vehicles?|motorcycles?|motorbikes?|trucks?|trailers?|motorhomes?|rvs?",
    "baggage": r"luggage|baggage|carry[ -]?on|bags?|suitcases?|backpacks?|lockers?|stow\w*",
    "parking": r"park(?:s|ing|ed)?|garages?|car parks?|lots?|valet",
    "seating": r"seat\w*|chairs?|sit|sitting|standees?",
    "meals": r"meals?|food|breakfast|lunch|dinner|eat\w*|drink\w*|beverages?|caf[eé]\w*|restaurants?|dining|snacks?",
    "internet access": r"wi[ -]?fi|internet|wireless|hotspot\w*",
    "power supply": r"chargers?|charging|power outlets?|power sockets?|usb|plugs?|electricity",
    "toilets": r"bathrooms?|restrooms?|toilets?|washrooms?|lavator\w*|wc",
    "lodging": r"cabins?|rooms?|berths?|overnight|accommodation\w*|hotels?|sleeper\w*",
    "smoking": r"smok\w*|vap\w*|cigarettes?|tobacco",
    "discounts": r"discount\w*|concession\w*|half[ -](?:fare|price)|promo\w*|reduced fares?|special rates?|savings?|coupons?",
    "payment": r"pay\w*|cash|coins?|debit|credit card\w*|bank\w*|contactless|currenc\w*|visa|mastercard|wallets?",
    "refunds": r"refund\w*|reimburse\w*|money back|credited|credit voucher\w*",
    "cancellations": r"cancel\w*|call(?:ed)? off|void\w*|interrupt\w*|suspend\w*|disrupt\w*",
    "changes": r"amend\w*|change\w*|modif\w*|rebook\w*|reschedul\w*|correct\w*",
    "reservations": r"book\w*|reserv\w*|prebook\w*|advanced? (?:purchase|sales?)|walk[ -]?up",
    "bank holidays": r"bank holidays?|holidays?|christmas|festive|new year",
    "schedules": r"schedul\w*|timetables?|times?|departures?|frequen\w*|every \d+|hours?|minutes?|daily|weekend\w*|\d{1,2}:\d{2}",
    "delays": r"delay\w*|late|miss(?:ed|ing)?|disrupt\w*|on time|weather",
    "connections": r"transfer\w*|connection\w*|connecting|interchange\w*",
    "return trip": r"return|round[ -]?trip|one[ -]?way",
    "boarding": r"board(?:ing|ed)?|check[ -]?in|embark\w*|queue\w*",
    "identification": r"passport\w*|identif\w*|id|licen[cs]e\w*|proof|documentation",
    "security": r"secur\w*|customs|immigration|inspect\w*|screening|border\w*",
    "account access": r"password\w*|log[ -]?in|sign[ -]?in|username\w*|reset\w*",
    "station access": r"entrances?|exits?|gates?|doors?|way in|way out|entry",
    "sales location": r"(?:ticket|sales|booking) (?:offices?|counters?|booths?|windows?)|in person|kiosks?",
    "lost property": r"lost (?:and found|property|items?)|left (?:on|behind)|misplaced|lost something",
}
PATTERNS = {label: re.compile(r"\b(?:"+pattern+r")\b") for label, pattern in SUBJECTS.items()}


def subjects(text):
    return {k for k, pattern in PATTERNS.items() if pattern.search(text)}


def conflict(question, passage, scores, margin):
    """Return possible missing subjects, never a claim that the operator has no policy."""
    nli, relevance = pair(scores)
    if type(margin) not in (int, float) or not math.isfinite(margin):
        raise ValueError("Missing or invalid reader score")
    if max(nli, relevance, margin) >= 0 or min(relevance, margin) > -MARGIN:
        return ()
    q, t = normal(question), normal(passage)
    focus, offered = subjects(q), subjects(t)
    if len(t.split()) < 4 or not focus or len([s for s in SPLIT.split(q) if s.strip()]) > 1:
        return ()
    if focus & offered:
        return ()
    # If both the passage ranker and the answer reader reject the text by twice
    # the existing margin, a conflicting subject can outweigh a generic yes/no.
    if offered and max(margin, relevance) <= -2*MARGIN:
        return tuple(sorted(focus))
    # A conditional reply can state the remedy without repeating the incident or restriction.
    if re.search(r"\b(?:what (?:happens|if)|what .{0,26}(?:info\w*|documents?|proof)|why|where .{0,30}board)\b", q):
        return ()
    if re.search(r"^(?:no|yes|certainly|absolutely|unfortunately|sure|of course|sorry)\b", t):
        return ()
    broad = {"reservations", "schedules", "changes", "boarding", "delays", "connections", "return trip"}
    specific = focus - broad
    if not specific:
        return ()
    if "discounts" in specific and re.search(r"\b(?:free|complimentary|rate|fare|no charge|save)\b|%", t):
        return ()
    if not offered and max(margin, relevance) > -MARGIN:
        return ()
    return tuple(sorted(focus))


def expand(before, question, lines, scores, read):
    """Add at most one check. Never downgrade an existing prompt or replace a selection."""
    if before.paired or before.checks.action != "review" or before.compare is not None:
        return before
    selected = before.scoped.original.selected
    # The answer can be distributed across the selected lines. Require every one to lack support.
    if any(max(pair(scores[i])) >= 0 for i in selected):
        return before
    for i in selected:
        gaps = conflict(question, lines[i], scores[i], read(question, lines[i]))
        if not gaps:
            return before
    reason = "support for " + ", ".join(gaps)
    check = Check({**before.checks.cues, reason: ()}, (reason,), ())
    return replace(before, checks=check, paired=True)


def review(question, lines, selected, scores, read):
    return expand(baseline(question, lines, selected, scores), question, lines, scores, read)
