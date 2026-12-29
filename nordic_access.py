"""Scandinavian advance arrangements, using original character offsets."""
from advice_context import AUDIENCE, passages, words
from access_evidence import guard

NEED = words(
    r"(?:el)?(?:rullestol|rullstol|kørestol)\w*|(?:reise|rejse|rese)?assistans(?:e|en)?|"
    r"(?:reise|rejse|rese)?assistance\w*|(?:påstignings|avstignings|ledsager|reise|rejse)?hjelp\w*|"
    r"(?:ledsager|rejse)?hjælp\w*|hjälp\w*|ledsag(?:ning|else|are|er)\w*|"
    r"funktions(?:ned|hind)\w*|funksjons(?:ned|hemm)\w*|"
    r"(?:nedsatt?|reduceret|redusert|begränsad) (?:rörlighet|bevegelighet|funktionsevne|mobilitet)")
ACTION = words(
    r"(?:forhånds|för)?best[äi]ll?\w*|(?:för)?boka\w*|book(?:e|es|a|ad|ing)?|"
    r"anmäl\w*|tilmeld\w*|ansøk\w*|kontakta?|kontakte[rs]?|ring(?:a|e|es)?|"
    r"meld(?:a|e|es)?(?: fra)?|meddel\w*|gi beskjed|s[äi]g(?:a|e)? (?:till|til)|"
    r"varsl\w*|inform[eé]r\w*|henvend\w*")
ADVANCE = words(
    r"senast|senest|mind?st|tidigast|i (?:god tid|förväg|forvejen)|"
    r"p[åa] forh[åa]nd|(?:forhånds|för)(?:bestill|bok|beställ)\w*|"
    r"(?:innan|f[øö]r) (?:din |du |en |planlagt |planerad )?(?:res|reis|rejs|avg[åa]ng|afgang|avgang|avres|avreis|afrej)\w*|"
    r"(?:vid|ved|under) (?:din |selve )?(?:biljett|billett?)?(?:bokning|booking|best[äi]llning|bestilling)\w*|"
    r"\d+\s*(?:tim(?:mar|er|me|e)?|dygn|døgn|minutter|minuter|dag[ea]r?|h)|"
    r"måste|må|ska|skal|kr[äeæ]v[es]\w*")
EXCLUDE = words(
    r"inte|ikke|ingen|inget|inga|utan|uden|uten|ej|frivillig\w*|"
    r"hotell?\w*|parkering\w*|sykkel\w*|cykel\w*|mat|mad|måltid\w*|(?<!om )bord|husdjur|kæledyr|kjæledyr|"
    r"bagag\w*|bagasj\w*|baggage\w*|åpningstid\w*|åbningstid\w*|öppettid\w*|"
    r"kundundersøk\w*|nyhetsbrev|nyhedsbrev|klag\w*|refusjon|återbetalning|försen\w*|"
    r"app(?:en)?|lösenord\w*|passord\w*|adgangskode\w*|betalning\w*|betaling\w*")
TRANSPORT = words(r"ombord|om bord|avstigning|påstigning|skift\w*|byte|station\w*|stasjon\w*|perrong\w*|"
                  r"terminal\w*|(?:gå|komme|komma) (?:av|på)|reise\w*|resa\w*|rejse\w*|tog\w*|tåg\w*|buss?\w*")
REFERENCE = words(r"du|dig|deg|din|oss|os|detta|dette|denne|denna|tjänsten|tjenesten|vi|vänligen|vennligst")
# Only named access needs justify a secondary prompt, never a generic help desk.
SPECIFIC = words(r"(?:el)?(?:rullestol|rullstol|kørestol)\w*|ledsag\w*|"
                 r"funktions(?:ned|hind)\w*|funksjons(?:ned|hemm)\w*|"
                 r"(?:reise|rejse|rese)assistan\w*|(?:nedsatt?|redusert|reduceret) (?:rörlighet|mobilitet|bevegelighet)")


def keyword(text):
    return AUDIENCE.search(text) or SPECIFIC.search(text)


def cue(text, row):
    if not row["condition_spans"] and (match := keyword(text)):
        return list(match.span())
    return None


def apply(text, row):
    if not NEED.search(text):
        return row
    for part, previous in passages(text.replace("\u00a0", " ")):
        s = part.text
        if EXCLUDE.search(s) or not ADVANCE.search(s) or not (action := ACTION.search(s)):
            continue
        source, need = part, NEED.search(s)
        if not need and previous and REFERENCE.search(s) and not EXCLUDE.search(previous.text):
            source, need = previous, SPECIFIC.search(previous.text)
        if not need or any(a <= part.left and b >= part.right-1 for a, b in row["condition_spans"]):
            continue
        if need.group().lower().startswith(("hjälp", "hjelp", "hjælp")) and not TRANSPORT.search(s):
            continue
        # A booking on its own can be a timetable or sales description.
        if action.group().lower() in ("kontakt", "booking") and not REFERENCE.search(s):
            continue
        span = [source.left, part.right]
        ids = sorted(k for k in row["model"] if source.left <= row["evidence"][k][0] < part.right)
        guard(row, span, ids)
        row.setdefault("advice", []).append(dict(span=span, reason="booking", adjacent=source != part,
                                                audience=source.span(need), action=part.span(action)))
    row["condition_spans"].sort()
    return row
