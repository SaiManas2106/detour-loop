"""Capture explicit Norwegian barriers, restricted boarding and route advice."""
import re

from access_evidence import guard
from access_limits import CONTACT, ADVANCE, RECOMMEND, RIDER, SENTENCE, UNRELATED
from advice_context import words
from passenger_priority import NON_PUBLIC

CHAIR = words(r"(?:el)?rullestol(?:ens|anes|enes|brukerens|brukarens)")
RECIPIENT = r"(?:vi|selskapet|føreren|mannskapet)"
MODAL = r"(?:må|bør|skal)"
NOTIFY = words(rf"(?:{RECIPIENT} {MODAL}|{MODAL} {RECIPIENT}) "
               r"(?:få (?:beskjed|melding)|varsles|kontaktast|kontaktes)")
BARRIER = words(r"(?:(?:har|er|finnes|finst|blir) (?:det )?(?:(?:dessverre|diverre|for tiden) )?"
                r"(?:ikke|ikkje|ingen|inga|ikkje nokon)|mangler|manglar|uten|utan) "
                r"(?:en |ein |ei )?(?:trinnfri(?:tt)?|trappefri(?:tt)?|stegfri(?:tt)?) "
                r"(?:inngang|tilgang|adkomst|tilkomst|atkomst|passasje|inngangsparti)")
PLACE = words(r"(?:inngang\w*|utgang\w*|brygg\w*|perrong\w*|plattform\w*|ombord|om bord|"
              r"balkong\w*|galleri\w*|dekk\w*|sal(?:en)?|inngangsparti\w*|etasj\w*|tribune\w*)")
DENIED = words(r"(?:ikke|ikkje) (?:mulig|mogleg) å (?:få |ta |komme |kome |gå )?(?:med |seg )?"
               r"(?:på|av|om bord|ombord|inn|ut|fram|til)|"
               r"(?:ikke|ikkje) (?:tilgjengel[ie]g|tilrettelagt|tilrettelagd|framkomeleg|tilpasset)")
ENTRANCE = words(r"(?:benytt\w*|bruke?|nytte?|gå|komme|kome|ta|følge?|følgje) "
                 r"(?:den |ei |en |ein |via |gjennom |til |ved |inn |andre |nordre |søndre |vestre |østre ){0,4}"
                 r"(?:\w*inngang\w*|\w*utgang\w*|\w*heis\w*|ramp\w*|omvei\w*|omveg\w*)")
PRIORITY = words(r"prioriterer|prioriteres|prioriterast|har (?:første)?prioritet|får fortrinn")
EVENT = words(r"innslipp\w*|innslepp\w*|ombordstigning\w*|påstigning\w*|ombordstiging\w*|"
              r"om bord|ombord|adgang\w*|innpass|avstigning\w*")
MANUAL = words(r"manuell\w* rullestol\w*")
POWER = words(r"(?:ikke|ikkje) (?:de |dei )?elektrisk\w*")
REQUIRED = words(r"må|skal|bør|ber|ønsker|ynskjer|vennligst")
LIMIT = words(r"(?:kan |skal |må )?(?:ikke|ikkje) (?:være |vere )?(?:over|overstige|overskride|"
              r"lengre enn|bredere enn|høyere enn|breiare enn|veie mer enn|vega meir enn) *"
              r"\d+(?:[,.]\d+)? *(?:cm|mm|kg|kilo|meter)")
CONFLICT = words(r"trenger ikke|treng ikkje|ikke lenger|ikkje lenger|er det sant|"
                 r"unntatt|med mindre|men andre|andre (?:passasjerer|reisende)|"
                 r"ikke bare|ikkje berre|likevel|øvelse\w*|forslag\w*|opphevet|test\w*|kurs\w*|"
                 r"informasjon om|rapport\w*|bestille mat|ansatte|artister|sykler|eksempel\w*")
NEGATION = words(r"ikke|ikkje|ingen|inga|aldri|uten|utan")


def link(s):
    if len(NEGATION.findall(s)) > 1 and NEGATION.search(LIMIT.sub("", s)):
        return
    if barrier := BARRIER.search(s):
        return barrier, None, "barrier"
    rider = RIDER.search(s) or CHAIR.search(s)
    if not rider:
        return
    if (denied := DENIED.search(s)) and PLACE.search(s):
        return rider, denied, "barrier"
    if (limit := LIMIT.search(s)) and not re.search(r"\b(?:hastighet|avstand|reisevei)\b", s, re.I):
        return rider, limit, "dimension"
    if MANUAL.search(s) and (power := POWER.search(s)) and EVENT.search(s):
        return rider, power, "power"
    if NEGATION.search(s):
        return
    if RECOMMEND.search(s) and (route := ENTRANCE.search(s)):
        return rider, route, "route"
    if EVENT.search(s) and (priority := PRIORITY.search(s)):
        return rider, priority, "entry"
    if ADVANCE.search(s) and REQUIRED.search(s) and (contact := NOTIFY.search(s) or CONTACT.search(s)):
        return rider, contact, "booking"


def apply(text, data):
    plain = text.replace("\u00a0", " ").replace("\u202f", " ")
    if not (RIDER.search(plain) or CHAIR.search(plain) or BARRIER.search(plain)):
        return data
    start = 0
    for end in [m.end() for m in SENTENCE.finditer(plain)] + [len(plain)]:
        raw = plain[start:end]
        left, start = start+len(raw)-len(raw.lstrip()), end
        s = raw.strip()
        if (not s or len(s) > 400 or "?" in s or "|" in s or
                any(t.search(s) for t in (NON_PUBLIC, UNRELATED, CONFLICT))):
            continue
        result = link(s)
        if not result:
            continue
        subject, action, reason = result
        if action and abs(subject.start() - action.start()) > 180:
            continue
        span = [left, left+len(s)]
        if any(a <= left and b >= span[1]-1 for a, b in data["condition_spans"]):
            continue
        guard(data, span, [])
        if action:
            data.setdefault("advice", []).append(dict(span=span, reason=reason, adjacent=False,
                audience=[left+subject.start(), left+subject.end()], action=[left+action.start(), left+action.end()]))
    data["condition_spans"].sort()
    return data
