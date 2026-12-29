"""Retain the audience of indirect passenger requests and explicit boarding limits."""
import re

from access_evidence import guard
from advice_context import words
from norwegian_actions import DISTINCT
from passenger_priority import NEGATIVE, NON_PUBLIC, OTHER, ROUTE_NEED, parts


HEAD = re.compile(r"(?im)^[ \t#•-]*(?:for |til )?(?:deg som (?:bruker|trenger) )?(?:(?:el)?rullestol"
                  r"(?:bruk(?:er|ar)(?:e|ar|ane|ne)?)?|reis(?:ende|ande) med rullestol|"
                  r"passasjerer med (?:rullestol|nedsatt mobilitet))"
                  r"(?: (?:med|på|i) [\w-]+){0,2}[ \t:]*\r?\n[ \t]*\Z")
ASK = words(r"(?:ber (?:vi (?:deg|dere)|deg|dere)|oppfordrer (?:vi )?(?:deg|dere)|"
            r"du (?:bes|må|bør)|vennligst|vi trenger|trenger vi) "
            r"(?:(?:også|om|å|vennligst|oss) ){0,4}(?:opplys(?:e)?|oppgi|angi|fortell(?:e)?|"
            r"inform(?:er|ere|asjon om)|melde fra|gi (?:oss )?(?:beskjed|melding)|kontakte? oss|"
            r"si (?:fra|ifra)|møte (?:opp|fram)|være (?:på plass|ved))")
LIMIT = words(r"(?:(?:det )?(?:forutsettes|kreves|er (?:en forutsetning|et krav)|tas (?:derfor )?forbehold om) at|"
              r"(?:må|skal) (?:(?:du|man|dere|ein) )?(?:selv |sjølv )?(?:kunne|klare|greie|være i stand til))")
MOTION = words(r"(?:gå|komme|ta seg|forflytte seg) (?:av|om bord|ombord|på|opp|ned|inn|ut|i land|til)|"
               r"(?:gå|klatre|forsere) (?:i )?trapp\w*|stige (?:på|av)")
ENTRANCE = words(r"(?:rullestol|hc)[ -]?inngang(?:en)?")
WHERE = words(r"(?:er|ligger|finnes|finn) (?:på|bak|foran|mellom|i|ved|til|under|mot|rundt|langs)")
OTHER_REQUEST = words(r"bestille mat|rabatt|tilbakemelding|nyhetsbrev|hittegods|refusjon|jobb|arbeidsplass|"
                      r"parkeringsplass|avbestilling|ansatt\w*|personalet|ombordpersonale\w*|"
                      r"tekniker\w*|mannskap\w*|sjåfør\w*|følgje\w*")


def apply(text, data):
    plain = text.replace("\u00a0", " ")
    if not (ROUTE_NEED.search(plain) or ENTRANCE.search(plain)):
        return data
    for part, _ in parts(plain):
        s = part.text
        if any(pattern.search(s) for pattern in (NEGATIVE, OTHER, NON_PUBLIC, DISTINCT, OTHER_REQUEST)):
            continue
        if any(a <= part.left and b >= part.right-1 for a, b in data["condition_spans"]):
            continue
        need = ROUTE_NEED.search(s)
        offset = part.left
        reason, action = "booking", ASK.search(s)
        if (entrance := ENTRANCE.search(s)) and (location := WHERE.search(s, entrance.end())):
            need, action, reason = entrance, location, "route"
        elif (limit := LIMIT.search(s)) and MOTION.search(s, limit.end()):
            action, reason = limit, "mobility"
        if not action:
            continue
        if not need:
            prior = plain[max(0, part.left-100):part.left]
            heading = HEAD.search(prior)
            if heading and heading.start() == 0 and part.left > 100 and plain[part.left-101] != "\n":
                continue
            if not heading or not (need := ROUTE_NEED.search(heading[0])):
                continue
            offset -= len(prior)-heading.start()
        if reason == "booking" and re.search(r"møte|være (?:på plass|ved)", action[0], re.I):
            reason = "arrival"
        span = [offset, part.right]
        guard(data, span, [])
        data.setdefault("advice", []).append(dict(span=span, reason=reason, adjacent=offset != part.left,
            audience=[offset+need.start(), offset+need.end()], action=part.span(action)))
    data["condition_spans"].sort()
    return data
