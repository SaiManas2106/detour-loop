"""Passenger-facing requests and routes, plus a conservative description filter."""
import re

from access_evidence import guard
from advice_context import words
from nordic_access import cue as original_cue
from passenger_priority import (ROUTE_NEED, NON_PUBLIC, TRAVEL, BOOK, NEGATIVE, ACTION, SECURE,
                                SIGNAL, parts, cue as prior_cue)

ACCESS = words(r"(?:el)?rullestol(?:en|ar|er|bruk(?:er|ar)(?:e|ar|ane|ne)?)?|"
               r"heisbruk(?:er|ar)(?:e|ar|ane|ne)?|(?:redusert|nedsett|nedsatt) "
               r"(?:bevegelighet|rørsleevne|mobilitet|funksjonsevne)|trinnfri (?:adkomst|tilgang)")
INDIRECT = (
    r"(?:(?:ta|komme|komma) (?:deg|seg|dykk) (?:frem|fram|til|inn|ut|på|over)|"
    r"(?:bruke?|benytt(?:e|a)?|nytt(?:e|a)?) (?:(?:seg|deg|dykk) av )?"
    r"(?:(?:den|vår|våre|denne|en|ei|ein|andre|nedre|øvre|alternative|tilrettelagte|vanlige|trinnfrie|nærmeste) ){0,3}"
    r"(?:\w*inngang\w*|\w*utgang\w*|adkomst\w*|heis(?:en)?|rampe\w*|dør(?:en|a)?|overgang\w*|passasj\w*)|"
    r"(?:gå|komme|komma) (?:rett |direkte )?(?:inn|ut|via|over)|"
    r"(?:velg|velge|velje) (?:inngang\w*|rute\w*|heis\w*|dør\w*))")
ROUTE = words(r"(?:må|kan|skal|bør|bes|anbefales|vil kunne) "
              r"(?:(?:du|de|dere|ein|man|også|med fordel|enkelt|heller|i stedet|i staden|eventuelt|å) ){0,3}"
              r"(?:" + INDIRECT + r"|(?:" + TRAVEL + r"))")
FIRST = words(r"(?:ved å |for å |vennligst |ver venleg å )?(?:" + INDIRECT + r"|(?:" + TRAVEL + r"))")
LINK = words(r"hvis|viss|dersom|når|om du|for (?:deg|de|dei|dere|personer|reisende|reisande|passasjerer|alle)|"
             r"tilrettelagt for|med (?:en )?rullestol|som (?:sitter|sit|bruker|brukar|treng\w*)")
ADDRESS = words(r"du|dere|deg|dykk|de som|reisende|reisande|passasjer\w*|kund\w*|besøk\w*")
REQUEST = words(r"(?:fyll(?:e|a)? (?:ut|inn) (?:\w*skjema\w*|søknad\w*)|reserver\w* (?:\w+ ){0,2}plass\w*|"
                r"møt(?:e|a)? (?:opp|fram|frem)|send(?:e|a)? (?:inn )?(?:\w*skjema\w*|søknad\w*))")
OBLIGATION = words(r"må|skal|bes|bør|vennligst|oppfordr\w*|ber vi|ber deg|anbefal\w*|seinast|senest|i god tid")
DISTINCT = words(r"dersom andre|unntatt|alternativt for andre|samstundes|derimot|utenom|kjøp\w*|refusjon\w*|"
                 r"reservasjon av bord|servering|restaurant\w*|parkeringsplass\w*|refunder\w*")

# Require an explicit, descriptive facility predicate. Mere lack of a known
# verb never qualifies. Uncertainty, a specific limit or a command wins.
INVENTORY = words(
    r"(?:er|har|finnes|finst) (?:også |derfor |godt |universelt |fast |spesielt |spesial)?"
    r"(?:utform[ae]t?|tilrettelag\w*|utstyrt|montert|reservert plass|tilgjengele?g\w*|tilgjengelig\w*)|"
    r"(?:god|enkel|lett) (?:fremkommelighet|framkome|tilkomst|adkomst)|"
    r"rullestolrampe\w*|rullestolplass(?:er|ar|ane|ene)")
RISK = words(
    r"skal|skulle|må|bør|kan|aldri|måtte|kun|ber|treng\w*|før|etter|alltid|om (?!bord)|"
    r"hvis|viss|dersom|når|unntatt|gjelder|du|din|deg|dere|ditt|vennligst|oppfordr\w*|"
    r"anbefal\w*|bruk|nytt|nytter|ta|velg\w*|gå|via|gjennom|utenom|bytt\w*|vent\w*|"
    r"inntil|opptil|minst|senest|seinast|innen|innan|høyst|maks\w*|bare|berre|kun|krever|"
    r"avhengig|begrens\w*|avgrens\w*|reserver(?:e|er|es)?|skjema\w*|stengt|stengde|ute av drift|"
    r"forbud\w*|forbod\w*|forhånd\w*|førehand\w*|midlertidig|avvik\w*|annenhver|"
    r"unntak\w*|eksklusiv\w*|ledsag\w*|assistans\w*|plikt\w*|kontakt\w*|forutsett\w*")
SERVICE_CHANGE = words(r"stengt\w*|stengde|ute av drift|midlertidig|ikkje tilgjengeleg|heisstans|"
                       r"innstilt\w*|forbud\w*|omkjøring\w*|skift\w*|ta (?:tog|buss) \d+")


def cue(text, row):
    span = prior_cue(text, row)
    if not ACCESS.search(text):
        return span
    if SERVICE_CHANGE.search(text):
        return original_cue(text, row)
    if span is None or not INVENTORY.search(text):
        return span
    if (re.search(r"\d|[?!;|]|\n\s*\n", text) or len(text) > 480 or
            any(p.search(text) for p in (RISK, NEGATIVE, BOOK, ACTION, REQUEST, SIGNAL, SECURE))):
        return span
    return None


def evidence(s):
    if NON_PUBLIC.search(s) or DISTINCT.search(s):
        return
    need = ROUTE_NEED.search(s)
    if not need:
        return
    if (request := REQUEST.search(s)) and OBLIGATION.search(s) and ADDRESS.search(s):
        return need, request, "booking" if not request[0].lower().startswith("møt") else "arrival"
    if (action := ROUTE.search(s, need.end())) and action.start()-need.end() < 100:
        return need, action, "route"
    # An imperative before a condition, or an explanatory infinitive that
    # directs someone to a facility adapted for the named passenger.
    for action in FIRST.finditer(s, 0, need.start()):
        start = re.sub(r"^[^\w]+", "", s[:action.start()]).rstrip(" ,:•–-")
        bridge = s[action.end():need.start()]
        if len(bridge) > 130 or (start and not re.search(r"\b(?:du|dere|kan|må|bør|skal|og)$", start, re.I)):
            continue
        if LINK.search(bridge) or (not start and re.match(r"\s+(?:for|med)\s*$", bridge, re.I)):
            return need, action, "route"


def apply(text, row):
    if not ROUTE_NEED.search(text):
        return
    for part, _ in parts(text.replace("\u00a0", " ")):
        if any(a <= part.left and b >= part.right-1 for a, b in row["condition_spans"]):
            continue
        if not (hit := evidence(part.text)):
            continue
        need, action, reason = hit
        span = [part.left, part.right]
        guard(row, span, [])
        row.setdefault("advice", []).append(dict(span=span, reason=reason, adjacent=False,
                                                audience=part.span(need), action=part.span(action)))
    row["condition_spans"].sort()
