"""Link bounded Norwegian access qualifications with their literal audience and action."""
import re

from access_evidence import guard
from advice_context import words
from boarding_requests import OTHER_REQUEST
from norwegian_actions import DISTINCT
from passenger_priority import NON_PUBLIC, ROUTE_NEED


RIDER = words(r"(?:el)?rullestol(?:en|ar|er|ane|ene|bruk(?:er|ar)(?:e|ar|ane|ne)?)?|"
              r"(?:redusert|nedsett|nedsatt) (?:mobilitet|bevegelsesevne|rørsleevne|funksjonsevne)|"
              r"(?:vansker|vanskar|problemer) med å (?:gå|komme|kome|bevege|røre|ta) (?:seg |deg |dykk )?\w*")
CAPACITY = words(r"(?:maks(?:imal)?(?:imum)?(?:vekt|belastning|kapasitet)?[.:]?|opptil|tåler|inntil|"
                 r"vektgrense(?:n)?(?: (?:er|på))?[:]?|maksimal vekt(?: på)?|høy(?:e)?st) *"
                 r"\d{1,4}(?:[.,]\d+)? *(?:kg|kilo(?:gram)?)")
EQUIPMENT = words(r"(?:(?:trappe|rullestol|plattform|løfte)?heis|rampe|løfteplattform)(?:en|a|er|ene)?")
ACCESS_ROUTE = words(r"(?:går|gå|via|benytt\w*|bruk\w*|adkomst|tilkomst|aksess|ombordstigning|inngang\w*|"
                     r"påstigning|avstigning|inkludert|samlet vekt)")
SEAT = words(r"(?:må|skal|bør|kan bare|kan berre|kan kun|bes) (?:du |dere |de |ein |man |å |alltid ){0,2}"
             r"(?:benytt\w*|bruke?|nytte?|sitte|sitje|plasseres|velg\w*|ta plass)(?: på| i| ved)? "
             r"(?:(?:den|det|de|ei|en|eit|et|første|siste|nedre|øvre|anvist\w*|merket|reserverte|egen) ){0,3}"
             r"(?:rad(?:en)?(?: \d+[a-z]?)?|sete(?:t)?|plassen|plass|område\w*|felt\w*|rullestolplass\w*)")
ESCORT = words(r"(?:må|skal|trenger|treng|kreves|krevst|er det nødvendig at) "
               r"(?:(?:du|man|ein|dere|de|selv|sjølv|eigen|egen|ha|ta|med|deg|dykk|en|ein|følges|av|reise) ){0,7}"
               r"(?:ledsager|ledsagar|følgje|reisefølge|hjelper|hjelpar|assistent)\w*")
EARLY = words(r"(?:møt(?:a|e|er)? (?:opp|fram|frem)|kom(?:me|mer|ma)?|vær(?:e|er|a)? på plass)"
              r" (?:(?:helst|litt|ekstra|i|god|godt|så|seinast|senest|minst|\d+|minutter|minutt|tid) ){0,5}"
              r"(?:tidlig|tidleg|før|på forhånd|i forkant|i god tid)")
RECOMMEND = words(r"anbefal\w*|tilrår|oppfordr\w*|ber vi|vi ber|ønsker at|må|bør|vennligst|helst|bes")
CONTACT = words(r"(?:ta(?:r)?|tek|tar) kontakt|henvende\w*|kontakte\w*|meld(?:e|er)? (?:fra|frå|ifra)|"
                r"gi(?:r)? (?:oss )?(?:beskjed|melding)")
ADVANCE = words(r"før (?:bestilling|avreise|avgang|du|dere|de|ankomst|turen|besøket)|på forhånd|på førehand|"
                r"i (?:god tid|forkant)|innen|innan|senest|seinast")
LINK = words(r"derfor|difor|i så fall|for dette|da|dette|behovet|i disse tilfellene|i slike tilfeller")
REFUSE = words(r"ikke|ikkje|ingen|aldri|uten å|utan å|unødvendig|frivillig|valgfritt|trenger ikke|"
               r"unntatt|med mindre|dersom andre|skal slippe|slipper|slipp|unntak")
UNRELATED = words(r"frakt|kolli\w*|bagasje\w*|servering|hittegods|levering\w*|rabatt|frivillige|"
                  r"presse|artist\w*|leverandør\w*|sykkel\w*|barnesete\w*|parkering\w*|billettpriser|kafé")
SENTENCE = re.compile(r"(?:[!?。;|\n]+|(?<!\d)\.(?!\d| *\d{1,4} *(?:kg|kilo))|(?<=\d)\.(?=\s+[A-ZÆØÅ]))")


def evidence(s, need):
    if need:
        if seat := SEAT.search(s):
            return seat, "seating"
        if escort := ESCORT.search(s):
            return escort, "escort"
        if (load := CAPACITY.search(s)) and EQUIPMENT.search(s) and ACCESS_ROUTE.search(s):
            return load, "capacity"
        if (arrival := EARLY.search(s)) and RECOMMEND.search(s):
            return arrival, "arrival"
    if (contact := CONTACT.search(s)) and ADVANCE.search(s) and RECOMMEND.search(s):
        return contact, "booking"
    return None


def apply(text, data):
    plain = text.replace("\u00a0", " ").replace("\u202f", " ")
    if not RIDER.search(plain):
        return data
    start, prior = 0, None
    for end in [m.end() for m in SENTENCE.finditer(plain)] + [len(plain)]:
        raw = plain[start:end]
        left, start = start+len(raw)-len(raw.lstrip()), end
        s = raw.strip()
        if re.search(r"\n\s*\n", raw):
            prior = None
        if not s:
            continue
        if (len(s) > 540 or "?" in s or "|" in s or
                any(t.search(s) for t in (NON_PUBLIC, OTHER_REQUEST, DISTINCT, UNRELATED))):
            prior = None
            continue
        need = RIDER.search(s) or ROUTE_NEED.search(s)
        source = left
        hit = evidence(s, need)
        if hit and not need and prior and LINK.search(s):
            source, need = prior
        prior = None
        if (source == left and need and not re.search(r"\n\s*\n", raw)
                and not s.endswith((";", "!"))):
            prior = left, need
        if not hit or not need or REFUSE.search(s):
            continue
        action, reason = hit
        if abs(source+need.start() - (left+action.start())) > (550 if source != left else 230):
            continue
        span = [source, left+len(s)]
        if any(a <= left and b >= span[1]-1 for a, b in data["condition_spans"]):
            continue
        guard(data, span, [])
        data.setdefault("advice", []).append(dict(span=span, reason=reason, adjacent=source != left,
            audience=[source+need.start(), source+need.end()], action=[left+action.start(), left+action.end()]))
    data["condition_spans"].sort()
    return data
