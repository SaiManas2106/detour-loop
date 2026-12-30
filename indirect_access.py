"""Tie Norwegian passenger guidance to an action or a short, explicit reference."""
import re

from access_evidence import guard
from access_limits import RIDER, ADVANCE, CONTACT, SENTENCE
from access_barriers import NOTIFY
from advice_context import words

AUDIENCE = words(r"rullestolplass\w*|rullestolset\w*|rullator\w*|bruk(?:er|ar) av rullestol|"
                 r"bevegelseshemme\w*|bevegelseshemma|rørslehemma|forflytningshemme\w*|"
                 r"avhengig av (?:heis|rampe)|begrenset (?:bevegelighet|rørlighet)|trinnfri (?:reise|adkomst)")
GATE = words(r"(?:skal |må |bør |kan |bes (?:om )?å |anbefales å |må då |må da )?"
             r"(?:bruk(?:e|er|ar)?|benytt(?:e|er|ar)?|nytt(?:e|ar)?|følg(?:e|er|je|jer)?|"
             r"gå(?:r)?|ta(?:r)?|ankomm(?:e|er)|kjem|kom(?:me|mer)|møt(?:e|er)?) "
             r"(?:(?:inn|ut|på|ved|via|frå|fra|for|gjennom|til|den|det|vår|vårt|ei|en|eit|ein|et|"
             r"andre|anvist\w*|eige\w*|egen|eget|eigne|østre|vestre|nordre|søndre|sør|nord|øst|vest) ){0,5}"
             r"(?:\w*inngang\w*|\w*utgang\w*|\w*innslipp\w*|\w*innslepp\w*|"
             r"\w*rampe\w*|\w*heis(?:en|a)?|adkomsten|bakveien|bakvegen)")
TARGET = words(r"inngang\w*|hovedinngang\w*|utgang\w*|heis\w*|rampe\w*|hovedinnslipp\w*")
PASSIVE = words(r"(?:må|skal|bør) (?:benyttes|brukes|nyttast|benyttast|brukast)")
FOLLOW = words(r"(?:følge|følgje|bruke|benytte|nytte) (?:vegen|veien|gangen|stien|passasjen|skilting\w*)")
WALK = words(r"(?:må|skal|må da|må då) (?:(?:du|de|ein|man|selv|sjølv|selvstendig|kunne|"
             r"vere|være|i|stand|til|å|på|egen|hånd|eiga|hand) ){0,10}(?:gå|flytte deg|forflytte deg|"
             r"forflytte seg|kome deg|komme deg|reise deg|stå oppreist|ta deg fram)")
MANDATE = words(r"må|skal|bør|ber|bed|oppfordrer|oppmodar|ønsker|ynskjer|vennligst|"
                r"viktig|anbefaler|tilrår|venleg|gjerne")
BOOK = words(r"ved (?:kjøp|bestilling|billettbestilling|reservasjon|tinging)|"
             r"før (?:kjøp|du|dere|de|avgang|avreise)|i forkant|ved (?:frammøte|oppmøte|ankomst|innslipp)")
BRIDGE = words(r"denne|desse|disse|dette|slik plass|slike plasser|behovet|i så fall|"
               r"på grunn av (?:dette|plass)|for å (?:bruke|benytte|nytte) (?:dem|dei)|derfor|difor")
PLACES = words(r"rullestolplass\w*|rullestolset\w*|reservert\w* (?:plass\w*|sete\w*)")
CANNOT = words(r"(?:ikke|ikkje) (?:mulig|mogleg) å (?:ta|ha|få) med(?: seg)?|"
               r"(?:ikke|ikkje) (?:garantere|sikre) (?:adgang|tilgang|plass|adkomst|tilkomst)|"
               r"(?:kan|får) (?:dessverre |diverre )?(?:ikke|ikkje) (?:tas med|ta med|takast med|komme om bord|kome om bord)")
BOARD = words(r"om bord|ombord|ombordstigning\w*|ombordstiging\w*|påstigning\w*|avstigning\w*|"
              r"rullestol\w*|båten|ferja|bussen|toget|flyet")
OTHER = words(r"ansatt\w*|tilsett\w*|tekniker\w*|sjåfør\w*|opplæring\w*|personalet|"
              r"frakt\w*|varer|leverandør\w*|bagasje\w*|barnevogn\w*|sykli\w*|sykkel\w*|"
              r"artister|presse\w*|publikum for øvrig|andre (?:gjester|passasjerer|reisende|reisande|besøkende)|"
              r"øvrige|bortesupportere|alle andre|hittegods|rabatt\w*|mat|servering|kafé\w*|"
              r"reservasjon av bord|pris\w*|parkering\w*|kurs\w*|test\w*|tilbakemelding\w*|"
              r"leie av|utleie|utlån|prosjekt\w*|trening\w*|øvelse\w*|informasjon om|rapport\w*")
NO = words(r"ikke|ikkje|ingen|inga|aldri|uten|utan|heller enn|valgfritt|unntatt|med mindre|"
           r"slipper|kan velge|enten|alternativt")
ASSOCIATION = words(r"for|ved|dersom|om|hvis|når|som|har du|bruker du|trenger du|til|med|"
                    r"hjelpemiddel\w*|rullestolbruk\w*|bevegelseshem\w*|avhengig")
TURN = re.compile(r",\s*(?:men|så|difor|derfor)\s+", re.I)
ASK = words(r"(?:ta|tek|tar) (?:gjerne|helst|tidleg|tidlig) kontakt")
PURPOSE = words(r"før (?:du|de|dere) (?:kjøper|bestiller|reserverer)|før billettkjøp|ved billettbestilling")
NEGATIVE_ACCESS = words(r"(?:ikke|ikkje) (?:alle|tilpasset|tilrettelagt|tilgjengeleg|tilgjengelig)")
ACTION_PREFIX = re.compile(r"^(?:ta|tek|gi|gje|kontakt|ring|meld|henvend)\b", re.I)


def need(s):
    return RIDER.search(s) or AUDIENCE.search(s)


def classify(s, rider, previous):
    action = CONTACT.search(s) or NOTIFY.search(s) or ASK.search(s)
    timing = ADVANCE.search(s) or BOOK.search(s)
    if not rider:
        if previous and previous[2] and TARGET.search(s) and (passive := PASSIVE.search(s)) and not NO.search(s):
            return passive, "entrance", previous[:2]
        if not previous or not action or not timing or NO.search(s):
            return
        if not (BRIDGE.search(s) or ACTION_PREFIX.match(s) and (previous[2] or PURPOSE.search(s))):
            return
        if not (MANDATE.search(s) or ACTION_PREFIX.match(s)):
            return
        return action, "booking", previous[:2]
    if (limit := CANNOT.search(s)) and BOARD.search(s) and not NO.search(CANNOT.sub("", s)):
        return limit, "boarding_limit", None
    if NO.search(s):
        return
    if (gate := GATE.search(s)) and (rider.start() < gate.start() or ASSOCIATION.search(s)):
        if not (re.search(r"\b(?:kan|kan også) (?:bruke|benytte|ta)\b", s, re.I) and not MANDATE.search(s)):
            return gate, "entrance", None
    if TARGET.search(s) and (passive := PASSIVE.search(s)):
        return passive, "entrance", None
    if (walk := WALK.search(s)) and (TARGET.search(s) or BOARD.search(s)):
        return walk, "transfer", None
    if (route := FOLLOW.search(s)) and TARGET.search(s):
        return route, "entrance", None
    if action and timing and (MANDATE.search(s) or ACTION_PREFIX.match(s)):
        return action, "booking", None


RESTRICTION = words(r"(?:ikkje|ikke) (?:høve|anledning|mulighet|moglegheit) (?:til|for) å (?:ta med|frakte|ha med)|"
                    r"(?:utilgjengelig\w*|utilgjengeleg\w*) for")
PHONE = words(r"ring(?: oss| til oss)?(?: gjerne| helst)? (?:på forhånd|på førehand|før avgang|før besøket)")
LINK = words(r"(?:tilrettelagt|tilrettelagd|tilpasset|tilpassa) for (?:el)?rullestol\w*")
PURCHASE = words(r"(?:skal|må|bør) (?:kjøpes|kjøpast|bestilles|bestillast|tingast|reserveres|reserverast)"
                 r"(?: (?:separat|for seg|på førehand|på forhånd|i forkant|før|via|ved|hos|gjennom|direkte|per))")
DIRECTED_PATH = words(r"(?:bes|bedne om|må|skal|bør) (?:om å |å )?(?:benytte\w*|bruke\w*|nytte\w*|følg\w*) "
                      r"(?:(?:den|ein|en|asfaltert\w*|merket\w*|skilta|skiltet|tilrettelagt\w*) ){0,3}"
                      r"(?:gangve[gi]\w*|gangsti\w*|stien|passasjen|omve[gi]\w*)|"
                      r"(?:må|skal|bør) (?:gå |trille |kjøre |køyre )?rundt (?:byg\w*|hus\w*)")
REQUEST = words(r"(?:gi|gje|meld) (?:oss )?(?:beskjed|melding|fra|frå) (?:til|ved|i|hos|hjå|på) "
                r"(?:\w*skranken|\w*kiosken|billett\w*|resepsjon\w*|innslipp\w*|inngang\w*|vert\w*)")
LINKED_BOOKING = words(r"(?:må|skal|nødt til å|nøydd til å|trenger å|treng å) (?:ta kontakt|kontakte|ringe)")
ACCESS_LINK = words(r"(?:disse|desse|slike|de aktuelle) (?:billett\w*|plass\w*|set\w*)")
PASSENGER = words(r"rullestolbruk\w*|bruk\w* av rullestol|med (?:el)?rullestol|"
                  r"sitter i (?:el)?rullestol|i (?:el)?rullestol|bevegelseshem\w*|rørslehem\w*")


def extra_action(s, rider, previous):
    """Keep transaction and route obligations local to their actual audience."""
    if rider and (rule := RESTRICTION.search(s)) and (BOARD.search(s) or PASSENGER.search(s)) and (
            "å " in rule[0] or PASSENGER.match(s[rule.end():].lstrip())):
        if not NO.search(RESTRICTION.sub("", s)) and not re.search(r"\b(?:dersom|hvis|viss|om|tidligere|var|kan bli|ble|blitt tilgjengelig)\b", s, re.I):
            return rule, "boarding_limit" if "å " in rule[0] else "barrier", None
    # Do not let a later prohibition on combining tickets cancel a separate
    # affirmative purchase instruction. Reject a negation of the purchase itself.
    if rider and PLACES.search(s) and (buy := PURCHASE.search(s)):
        if not NO.search(s[:buy.end()]) and not re.search(r"\b(?:unntatt|med mindre|dersom|hvis|viss)\b", s, re.I):
            return buy, "booking", None
    if NO.search(s):
        return
    if not rider:
        if previous and previous[2] and ACCESS_LINK.search(s) and (call := LINKED_BOOKING.search(s)):
            return call, "booking", previous[:2]
        if previous and ACTION_PREFIX.match(s) and ADVANCE.search(s) and (call := CONTACT.search(s) or ASK.search(s)):
            context = previous[1].string
            if PASSENGER.search(context) or LINK.search(context) or BOARD.search(context) and TARGET.search(context):
                return call, "booking", previous[:2]
        return
    if (call := PHONE.search(s)) and PASSENGER.search(s):
        return call, "booking", None
    if (path := DIRECTED_PATH.search(s)) and PASSENGER.search(s[:path.start()]):
        return path, "route", None
    if (tell := REQUEST.search(s)) and rider.start() < tell.start():
        return tell, "booking", None


def apply(text, data, *, extended=False):
    plain = text.replace("\u00a0", " ").replace("\u202f", " ")
    if not need(plain):
        return data
    start, previous = 0, None
    for end in [m.end() for m in SENTENCE.finditer(plain)] + [len(plain)]:
        raw = plain[start:end]
        left, start = start+len(raw)-len(raw.lstrip()), end
        s = raw.strip()
        if re.search(r"\n\s*\n", raw):
            previous = None
        if not s:
            continue
        if len(s) > 410 or "?" in s or "|" in s or OTHER.search(s):
            previous = None
            continue
        # A negative inventory statement can precede a positive requirement.
        # Only the later clause may supply both the passenger and the action.
        for turn in TURN.finditer(s):
            if NO.search(s[:turn.start()]) and need(s[turn.end():]):
                left += turn.end()
                s = s[turn.end():]
                previous = None
                break
        rider = need(s)
        result = classify(s, rider, previous)
        if extended and not result:
            result = extra_action(s, rider, previous)
        previous = None
        if rider and (not NO.search(s) or NEGATIVE_ACCESS.search(s)) and not s.endswith((";", "!")):
            previous = left, rider, bool(PLACES.search(s))
        if not result:
            continue
        action, reason, prior = result
        origin, audience = prior or (left, rider)
        if abs(left+action.start() - origin-audience.start()) > (380 if prior else 190):
            continue
        span = [origin, left+len(s)]
        if any(a <= left and b >= span[1]-1 for a, b in data["condition_spans"]):
            continue
        guard(data, span, [])
        data.setdefault("advice", []).append(dict(span=span, reason=reason, adjacent=bool(prior),
            audience=[origin+audience.start(), origin+audience.end()], action=[left+action.start(), left+action.end()]))
    data["condition_spans"].sort()
    return data
