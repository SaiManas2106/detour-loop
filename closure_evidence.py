"""Connect a specific lift to a restriction within its own clause.

These rules add source evidence. They never nominate a passenger alternative,
propagate a closure across a list, or infer a unit from the destination.
"""
import re
from access_evidence import key
from clause_reader import UNIT
from multilingual_review import STOP

# Keep the equipment label adjacent to a singular noun. Spaces in an asset
# code are allowed only after an uppercase prefix, e.g. two letters + digits.
LIFT = re.compile(
    rf"\b(?:(?P<de>aufzug|fahrstuhl)|(?P<it>ascensore))\s+"
    rf"(?:(?:n(?:r|o)?(?:\.[º°]?|[º°]|(?=\s))|numero\b|nummer\b|#|№)\s*)?"
    rf"(?P<unit>(?-i:[A-Z]{{2,4}}[ \t]+)\d{{1,5}}[A-Z]?|{UNIT})(?![\w/+:–-]|\.\d)", re.I)
OTHER = re.compile(
    r"\b(?:aufzug|aufzüge|fahrstuhl|lift|rolltreppe|ascensor[ei]|scala mobile|"
    r"montacarichi|elevator)\b", re.I)
VETO = re.compile(
    r"\b(?:wenn|falls|sofern|nicht|kein\w*|weder|würde|könnte|wäre|war|wieder|"
    r"vielleicht|beispiel|se|qualora|nessun\w*|non|ipot\w+|caso|potrebbe|sarebbe|"
    r"era|nuovamente|ripristinat\w*|riattivat\w*|esempio)\b", re.I)
# A relative or positional qualifier may describe the platform. Keep it
# between the subject and predicate. Do not treat free text as a qualifier.
DE_SITE = (r"(?:an|zu|von|vom|am|zum|zur|in|im|für|zwischen|bei)\s+"
           r"(?:(?:den|dem|der|das|die)\s+)?(?:gleis(?:e|en)?|bahnsteig(?:e|en)?|"
           r"eingang|ausgang|unterführung|passage|haltestelle|bahnhof|ebene|straße)\b"
           r"[^,;.!?\n]{0,48}")
DE_TAIL = re.compile(
    rf"^\s*(?:,\s*der\s+{DE_SITE}\s*,|\(\s*{DE_SITE}\s*\)|{DE_SITE})?"
    r"\s*[:–-]?\s*(?:(?:ist|bleibt|wird)\s+)?(?:(?:aktuell|derzeit|weiterhin|vorübergehend|"
    r"momentan|leider|bis auf weiteres)\s+){0,3}"
    r"(?:au(?:ß|ss)er betrieb|gesperrt|defekt|stillgelegt|ausgefallen|abgeschaltet)\b", re.I)
DE_IMPLIED = re.compile(r"(?:\bist|\bbleibt|\bwird)\s+(?:der\s+)?$", re.I)
IT_FAULT = r"(?:fuori (?:dal |di )?servizio|ferm[oa]|guast[oa]|inagibile|indisponibile|chius[oa]|sospes[oa])"
IT_PRE = re.compile(
    rf"\b(?:(?:è|resta|rimane|sarà|risulta)\s+)?(?:(?:temporaneamente|attualmente|ancora)\s+)?"
    rf"{IT_FAULT}\s+(?:(?:l['’]|il\s+)?(?:impianto(?:\s+di\s+risalita)?\s*)?\(?\s*(?:l['’])?)$", re.I)
IT_TAIL = re.compile(
    rf"^\s*\)?\s*(?:(?:della stazione di|alla stazione di|al binario|di banchina|"
    rf"a servizio (?:di|del|della))\s+[^,;.!?\n]{{1,58}}?\s+)?"
    rf"[:–-]?\s*(?:(?:è|sarà|resta|rimane|risulta)\s+)?"
    rf"(?:(?:temporaneamente|attualmente|ancora|momentaneamente)\s+){{0,2}}{IT_FAULT}\b", re.I)
INVALID_GAP = re.compile(
    r"\b(?:zug|bus|treppe|tür|schalter|scala|treno|stazione chiusa|ingresso|"
    r"binario chiuso|benutzen|nutzen|prendere|utilizzare|funziona|betriebsbereit|"
    r"offen|funzionante|aperto|disponibile|verfügbar|in betrieb|im betrieb)\b", re.I)


def identifiers(text):
    """Emit the exact equipment span only when the explicit restriction belongs to it."""
    for start, end in clauses(text):
        line = text[start:end]
        if len(line) > 400 or VETO.search(line) or text[end:end+1] == "?":
            continue
        for match in LIFT.finditer(line):
            before, after = line[:match.start()], line[match.end():]
            # Unpunctuated "No12" or "Nr12" can also mean "number 12".
            # Do not silently choose another reading for these abbreviations.
            if re.match(r"^(?:nr|no)\d", match["unit"], re.I):
                continue
            # Do not let a second noun, a contrast or a coordinated subject
            # inherit a predicate that belongs to a different device.
            if OTHER.search(before) or re.match(r"\s*(?:/|\+|–\s*\d|-\s*\d|,\s*\d|\b(?:und|oder|e|o)\b)", after, re.I):
                continue
            if match["de"]:
                tail = DE_TAIL.match(after)
                if not tail or OTHER.search(tail[0]) or INVALID_GAP.search(tail[0]):
                    continue
                if "," in tail[0] and not (DE_IMPLIED.search(before) or
                        re.search(r",\s*(?:ist|bleibt|wird)\b", tail[0], re.I)):
                    continue
            else:
                tail = IT_TAIL.match(after)
                if not IT_PRE.search(before) and (not tail or OTHER.search(tail[0]) or INVALID_GAP.search(tail[0])):
                    continue
            yield key(re.sub(r"\s+", "", match["unit"])), [start+i for i in match.span("unit")]


def clauses(text):
    start = 0
    for stop in STOP.finditer(text):
        yield start, stop.start()
        start = stop.end()
    yield start, len(text)


def apply(text, row, record):
    for unit, span in identifiers(text):
        # A previous parser may have interpreted a leading N as a number
        # marker. A suffix of one printed asset is not a second closure.
        partial = [r for r in row["affected"] if span[0] < r["span"][0]
                   and r["span"][1] == span[1] and unit.endswith(r["id"])]
        if partial:
            row["affected"] = [r for r in row["affected"] if r not in partial]
            for conflict in row["conflicts"]:
                conflict["affected_spans"] = [s for s in conflict["affected_spans"]
                                              if not any(r["span"] == s for r in partial)]
            row["conflicts"] = [c for c in row["conflicts"] if c["affected_spans"]]
        if any(span[0] < b and span[1] > a for a, b in (r["span"] for r in row["affected"])):
            if partial and any(r["span"] == span and r["id"] == unit for r in row["affected"]):
                row.setdefault("closure_links", []).append(span)
            continue
        record(row, unit, span)
        row.setdefault("closure_links", []).append(span)
    return row
