"""Separate passenger instructions from descriptions. No operator data or lift decisions."""
import re
from access_evidence import guard
from advice_context import Clause, words, BREAK, DISTRACTOR, UNREQUIRED
from multilingual_review import STOP
from nordic_access import NEED, EXCLUDE, ACTION, ADVANCE, SPECIFIC, cue as earlier_cue


SERVICE = words(r"assistan(?:se|sen|ce|s|ser)|ledsag(?:ing|ning|else)\w*|"
                r"(?:spesielle|særlige|særlege|särskilda|spesifikke) behov|"
                r"tilrettelegging\w*|bistand|hjelp (?:til|på|med|om bord)|"
                r"(?:nedsatt|nedsett) (?:funksjonsevne|rørsleevne)|bevegelseshemme\w*")
BOOK = words(r"bestill\w*|book\w*|bok(?:a|ar|as|ning)\w*|anmod\w*|forespør\w*|"
             r"ta kontakt|kontakt(?:a|e)?|gi (?:oss )?(?:beskjed|melding)|varsl\w*|ring\w*|"
             r"meld\w* (?:ifra|frå|fra|inn)|send\w* (?:inn|e-?post|skjema\w*)")
AHEAD = words(r"i forkant|før (?:du|avreise|avgang|turen|reisa)|på førehand|i førevegen|"
              r"seinast|på forhånd|innan|senest|minst|treng\w*|må|bør|skal|kreves")
REFER = words(r"du|din|denne|dette|det|tjenest\w*|tenest\w*|skjema\w*|bestilling\w*|"
              r"bokningen|oss|deg|de[gt]ta|tjänst\w*|vennligst")
SIGNAL = words(r"(?:trykk|bruk|benytt|använd|tr[yi]ck|benyt|brug)\w*")
BUTTON = words(r"\w*(?:knapp|knap|signal)\w*|(?:gi|gje) tegn")
SECURE = words(r"(?:skal|må|måste|ska|bør|husk)\s+(?:alltid\s+|å\s+|vara\s+|være\s+|bli\s+)*"
               r"(?:sikr|fest|lås|brems|spänn|spænd|fastspænd)\w*|"
               r"(?:fest|lås|sikre|spenn fast|spänn fast) (?:din |egen )?(?:rullestol|rullstol|kørestol)\w*")
OTHER = words(r"barnevogn|billettpriser|rabatt|refusjon|glemt|hittegods|savnet|gruppereis\w*|"
              r"avbestill\w*|frakt|bilplass|servering|kafé|bestillingsbuss")
NEGATIVE = words(r"ikkje|ingen|ikke|inte|ej|aldri|aldrig|unødvendig|frivillig|unntatt")
# Quiet the optional prompt only when there is positive evidence of an inventory.
# A bare passenger noun, deadline, condition or operational verb stays visible.
FACILITY = words(
    r"utstyr\w*|utrustad\w*|försedd\w*|udstyret|l[åa]g(?:t|golv)\w*|lavgulv\w*|laventr\w*|"
    r"rull(?:e)?stol(?:s?rampe?|s?heis|s?plass\w*)|plad[sz] til|utrymm\w*|"
    r"(?:finns|finnes|har|er|är) (?:det |egne |spesielle )?(?:en |et |ei )?(?:ramp\w*|heis\w*|plass\w*|platser\w*)|"
    r"ramper?|ramperna|ramperne|lugarer|accessible (?:seats?|toilets?|cabins?)|wheelchair spaces?|"
    r"fitted|equipped|ramps?|low[- ]floor|rollstuhl(?:rampen?|pl[aä]tze)|niederflur\w*|stellflächen|"
    r"rampes?|équip\w*|aménagements?|quais|pedan[ae]|ramp[ae]s?|equipad[oa]s?|espacio adaptado")
PRESERVE = words(
    r"du|deg|din|dit|ditt|dig|må|skal|ska|bør|borde|trenger|kan bare|kun|ber vi|alltid|"
    r"använd\w*|benytt\w*|ombordstigning|beskjed|måste|krever|kräver|før|innan|dersom|hvis|om|"
    r"only|if|unless|must|need|you|your|please|use|ask|contact\w*|passengers? should|"
    r"before|after|advance|reserv\w*|require\w*|book\w*|notify|confirm\w*|call|advise\w*|"
    r"bitte|m[üu]ssen|wenn|vorher|nutzen|sie|votre|vous|utilis\w*|veuillez|si|deve\w*|"
    r"oblig\w*|solicit(?:e|ar|a|ad|ando|en)\w*|necesari\w*|antes|debe\w*|prima|só|solo|nur|interdit\w*|"
    r"van tevoren|moet\w*|gebruik\w*|sauf|sólo|erforderlich|spätestens|ordre|mandatory|prohibit\w*|"
    r"(?:timmar|timer|hours?|minut\w*|heures?|horas?|stunden|giorni|ore)")


def cue(text, row):
    span = earlier_cue(text, row)
    if span is None or not FACILITY.search(text):
        return span
    # French "du" is an article. Do not treat it as a Scandinavian pronoun.
    # Similarly a noun phrase like "use of" need not be an instruction.
    evidence = text
    if re.search(r"\b(?:fauteuils? roulants?|mobilité réduite|personnes? handicapées?)\b", text, re.I):
        evidence = re.sub(r"\bdu\b", " ", evidence, flags=re.I)
    evidence = re.sub(r"\b(?:brug af|use of)\b", " ", evidence, flags=re.I)
    if not any(p.search(evidence) for p in
            (PRESERVE, BOOK, ADVANCE, ACTION, NEGATIVE, SECURE, SIGNAL, UNREQUIRED)):
        return None
    return span


def parts(text):
    end = 0
    prev = None
    for limit in [m.end() for m in STOP.finditer(text)] + [len(text)]:
        raw = text[end:limit]
        left, end = end + len(raw) - len(raw.lstrip()), limit
        s = raw.strip()
        if not s:
            continue
        if len(s) > 500 or any(x in s for x in "?？|;") or any(p.search(s) for p in
                (NEGATIVE, DISTRACTOR, UNREQUIRED, EXCLUDE)):
            prev = None
            continue
        current = Clause(s, left, left + len(s))
        if prev and (left-prev.right > 6 or BREAK.search(text[prev.right:current.right])):
            prev = None
        yield current, prev
        heading = len(s.split()) <= 7 and len(s) < 70 and SERVICE.search(s)
        prev = current if heading or s.endswith((".", "。")) else None


def evidence(part, prev):
    s = part.text
    need = SPECIFIC.search(s)
    if need:
        if (button := SIGNAL.search(s)) and BUTTON.search(s):
            return part, need, button, "signal"
        if securing := SECURE.search(s):
            return part, need, securing, "secure"
    if OTHER.search(s) or not (ADVANCE.search(s) or AHEAD.search(s)):
        return
    action = BOOK.search(s)
    if not action:
        return
    need = SERVICE.search(s) or need
    if need:
        return part, need, action, "booking"
    if prev and REFER.search(s) and not OTHER.search(prev.text) and (need := SERVICE.search(prev.text)):
        return prev, need, action, "booking"


def apply(text, row):
    if not (NEED.search(text) or SERVICE.search(text)):
        return row
    for current, prev in parts(text.replace("\u00a0", " ")):
        hit = evidence(current, prev)
        if not hit or any(a <= current.left and b >= current.right-1 for a, b in row["condition_spans"]):
            continue
        source, need, action, reason = hit
        span = [source.left, current.right]
        ids = sorted(k for k in row["model"] if source.left <= row["evidence"][k][0] < current.right)
        guard(row, span, ids)
        row.setdefault("advice", []).append(dict(span=span, reason=reason, adjacent=source != current,
                                                audience=source.span(need), action=current.span(action)))
    row["condition_spans"].sort()
    return row
