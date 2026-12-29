"""Conservative postchecks for directions split over a paragraph or list."""
import re

import clause_reader as cr
import entry_review
import handoff_reader as section
from passenger_scope import access, separate, units

# An explicit ordinal followed by "floor" ends a journey. A bare "to 4"
# could still extend an equipment range. Leave those cases unresolved.
ORDINAL = re.compile(
    r"^\s*[-•*]?\s*(?:please\s+)?(?:take|ride|use|board)\s+(?:the\s+)?"
    r"(?:lift|elevator)\s+#?(" + cr.UNIT + r")\s+(?:up |down )?to\s+(?:the\s+)?"
    r"\d{1,3}(?:st|nd|rd|th)\s+floor\s*[.!]?\s*$", re.I)
CONTINGENCY = re.compile(
    r"^\s*(?:residents?|passengers?|visitors?|guests?|riders?|customers?|tenants?)\b"
    r"(?: [\w'-]+){0,7} may use (?P<lifts>(?:lifts|elevators) #?" + cr.SERIES + r") "
    r"(?:when|if) (?:lift|elevator) #?(?P<other>" + cr.UNIT + r") "
    r"is (?:unavailable|closed|out of (?:use|service))\s*\.?\s*$", re.I)
BLOCK = re.compile(r"\b(?:no|except|never|not|instead|only|denied|without|staff|contractors?|"
                   r"maintenance|freight|cargo|delivery|deliveries|workers?|employees?|loading|"
                   r"restricted|goods|prohibited|example|sample|hypothetical|avoid|evacuation)\b|"
                   r"금지|전용|직원|물품|화물|반입|作業員|貨物", re.I)
DRIVER = re.compile(r"(?:driving|arriving by car|by road|for motorists|car access)\s*:?", re.I)
PARKING = re.compile(r"\b(?:park(?:ing)?|garage|vehicle|motorists?|car park)\b", re.I)
SECURITY = re.compile(r"\b(?:need to|must|required to|have to) (?:sign in|check in|register|show (?:your )?id)"
                      r"(?: [\w'-]+){0,5} (?:security|reception|front desk)\b", re.I)
LOADING = re.compile(r"^(?:(?:\d+[.)]?\s*)?(?:장비|화물|물품|자재)\s*(?:반입|반출)(?:구|방법|안내)?|"
                     r"(?:(?:goods|freight|delivery|cargo) (?:access|route|entrance|instructions)))\s*:?$", re.I)
NOTE = re.compile(r"끌차|카트|운반용|대차|하역|수용규모|최대\s*\d|적재|"
                  r"\b(?:weight|capacity|trolleys|carts?|maximum load|kg)\b", re.I)
PUBLIC = re.compile(r"\b(?:passengers?|guests?|customers?|visitors?|public)\b|승객|방문객|고객|일반인|관람객", re.I)


def direct(line, data):
    text = line.text
    ordinal = ORDINAL.fullmatch(text)
    if ordinal:
        key = access.key(ordinal[1])
        pos = access.absolute(line.start, ordinal.span(1))
        if data["evidence"].get(key) == pos:
            cr.emit(data, None, [(key, pos)], "ride", line.span, False)
            if key in data["model"]:
                data["status_limits"] = [s for s in data.get("status_limits", [])
                                         if not (line.start <= s[0] <= pos[0] < s[1] <= line.span[1])]
        return
    hit = CONTINGENCY.fullmatch(text)
    if not hit:
        return
    groups = list(units(hit["lifts"], line.start + hit.start("lifts")))
    if len(groups) != 1 or groups[0][1] != len(hit["lifts"]):
        return
    members = groups[0][2]
    if len(members) < 2 or access.key(hit["other"]) in {k for k, _ in members}:
        return
    # Keep a condition even when every member already has a passenger role.
    cr.emit(data, None, members, "ride", line.span, True)


def apply(text, data, record):
    plain = text.translate(cr.WIDE)
    if not cr.NOUN.search(plain):
        return
    start, loading, driver, limited = 0, None, None, False
    for raw in plain.split("\n"):
        line = cr.Segment(raw.strip(), start + len(raw) - len(raw.lstrip()))
        start += len(raw) + 1
        s, span = line.text, line.span
        if not s or "|" in s:
            loading, driver, limited = None, None, False
            continue
        if LOADING.fullmatch(s):
            loading, driver, limited = 0, None, True
            continue
        if PUBLIC.search(s):
            loading = None
        if loading is not None:
            # At most two intervening cart or capacity notes. A new heading,
            # blank line or unrelated text always breaks the link.
            if NOTE.search(s) and loading < 2 and not re.search(r"탑승|승차|\b(?:take|ride|use)\b", s, re.I):
                loading += 1
                continue
            if (section.RIDE.search(s) and cr.NOUN.search(s) and not section.STOP.search(s)
                    and not cr.CREW.search(s)
                    and not section.ASSIST.search(s)):
                found = [(k, data["evidence"][k]) for k in data["model"]
                         if span[0] <= data["evidence"][k][0] < span[1]]
                if found:
                    separate(data, "goods", found, span)
            loading = None
        limited |= bool(BLOCK.search(s))
        if not limited:
            direct(line, data)
        if DRIVER.fullmatch(s):
            driver = line.start
            continue
        if driver is not None:
            if not PARKING.search(s):
                driver = None
            else:
                ids = [k for k in data["model"] if span[0] <= data["evidence"][k][0] < span[1]]
                if ids:
                    access.guard(data, [driver, span[1]], sorted(ids))
                    driver = None
        if SECURITY.search(s) and cr.NOUN.search(s):
            access.guard(data, span, [])
    # Multiple entry phrases signal a need to compare instructions. Never
    # turn their order into a proposed route or add IDs from nearby numbers.
    hints = entry_review.unresolved(text, data)
    for row in list(data.get("approaches", [])):
        # A leading label cannot govern a second entry inside the same line.
        a, b = row["span"]
        if any(a + len(row["label"]) <= item["cue"][0] < b for item in hints):
            data["approaches"].remove(row)
            data["ambiguous_approach"] = True
            data["qualified"] = [q for q in data["qualified"] if q["span"] != row["span"]]
    for item in hints:
        access.guard(data, item["context"], [])
    data["model"].sort()
    data["condition_spans"].sort()
    for hit in data["affected"]:
        if hit["id"] in data["model"]:
            record(data, hit["id"], hit["span"])
