"""Find missing details in a station draft without consulting ranks, reference answers or a model.

A candidate is a cue for an editor, never a proof. Missing a cue cannot prove the contrary.
Only scan current text from the same station. Never reach out to a search service.
"""
from dataclasses import dataclass
import re
import unicodedata


def _normalize(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 4096:
        raise ValueError("Check the question and draft text")
    return " ".join(unicodedata.normalize("NFKC", text).casefold().replace("–", "-").split())


def _words(pattern):
    return re.compile(r"(?<!\w)(?:" + pattern + r")(?!\w)")


@dataclass(frozen=True)
class Detail:
    label: str
    question: re.Pattern
    marker: re.Pattern
    scoped: bool


def _detail(label, question, marker, scoped=False):
    return Detail(label, _words(question), _words(marker), scoped)


_NUMBER = r"(?:\d+(?:[.,]\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|half)"
_DURATION = _NUMBER + r"[ -]?(?:(?:extra|additional|business|working) )?(?:seconds?|minutes?|mins?|hours?|hrs?|days?|weeks?)"
_TIME = (r"\d{1,2}(?::\d\d|[ ]?[ap]\.?m\.?)|midnight|noon|all day|24/7|round the clock|"
         r"(?:until|from|by|on) \w+ (?:morning|evening|afternoon|night)")
_PRICE = (r"[$£€]\s*\d+(?:[.,]\d+)?|" + _NUMBER + r"\s*(?:pence|cents?|dollars?|pounds?|euros?|kr)"
          r"|(?<!step-)(?<!step )free(?![ -](?:entry|access|route))|complimentary|no (?:extra |additional )?(?:cost|charge|fee)"
          r"|included in (?:the |your )?(?:price|fare)|no fare|half (?:price|fare)")
_MEASURE = r"\d+(?:[.,]\d+)?\s*(?:mm|cm|m|inches|feet|ft|metres?|meters?|centimetres?|centimeters?)"
_LIMIT = r"no (?:set |fixed )?(?:size |height |width |length )(?:limit|restriction)s?"
_RULES = (
    _detail("size or clearance",
            r"how (?:big|wide|tall|long and wide)|width|wide enough|dimensions?|clearance|"
            r"maximum (?:size|height|length)|size (?:limit|restrictions?)|fit(?:s|ting)?|"
            r"get through (?:the )?(?:doors?|gates?)|\d+\s*(?:mm|cm|inches)",
            _MEASURE + "|" + _LIMIT + r"|(?:will|can|cannot|won't|does not) fit|side by side|too (?:wide|tall|large)"),
    _detail("weight limit",r"weight|weighs?|how heavy|load limit|kilograms?|kg|pounds? (?:in weight|maximum)",
            _NUMBER + r"\s*(?:kgs?|kilograms?|lbs?|pounds?|tonnes?)|no (?:maximum |fixed )?weight (?:limit|restriction)s?"),
    _detail("capacity",r"how many(?! (?:minutes?|days?|hours?|weeks?|times|stops?|trips?|zones?|miles?))|capacity|party of|maximum number|group of",
            r"(?:up to|capacity (?:of |is )?|maximum (?:of )?|at most|room for|space for|holds?|accommodates?)\s*"+
            _NUMBER + r"|"+_NUMBER+r" (?:spaces?|seats?|bikes?|bicycles?|passengers?|wheelchairs?|people)|unlimited capacity"),
    _detail("advance notice",r"(?:how (?:long|early|far)|when).{0,55}(?:in advance|before|book|reserve)|"
            r"(?:notice|book|reserve).{0,45}(?:needed|required|before|ahead|advance)",
            _DURATION + r"|no (?:advance )?(?:booking|notice|reservation) (?:needed|required)|"
            r"(?:book|reserve|call|request).{0,40}(?:before|by) (?:the day|noon|midnight|\d)"),
    _detail("elapsed time",r"how (?:many (?:minutes|hours)|much (?:extra )?time)|"
            r"how long (?:does|will|is|would|to)(?!.{0,35}valid)|(?:walking|transfer|journey|travel) time|(?:minutes?|hours?) (?:faster|slower)",
            _DURATION + r"|immediately|instantly"),
    _detail("service frequency",r"how (?:often|frequently)|frequency|intervals?|headway",
            r"(?:every|once|twice|times (?:an?|per)) .{0,20}(?:minutes?|hours?|days?)|hourly|daily|half.hourly|on demand"),
    _detail("date",r"which date|what date|a date for|on what day|reopening date",
            r"\d{1,4}[-/]\d{1,2}[-/]\d{1,4}|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d+|"
            r"\d{1,2}(?:th|st|rd|nd)? (?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*|today|tomorrow"),
    _detail("time of day",r"what time|how (?:late|early)|clock time|(?:opening|closing|departure) times?|"
            r"earliest time|by when|cut[ -]?off|(?:when|what time).{0,48}(?:due|open|close|start|finish|leave|depart|arrive|shut)",
            _TIME,True),
    _detail("expiry or validity period",r"expire[sd]?|expiry|valid until|how long .{0,22}valid|last day|expiration",
            r"(?:valid|accepted|expires?|use (?:it|them)|good) .{0,55}(?:until|before|through|on |for |end of|midnight|noon|\d)"
            r"|(?:do(?:es)? not|never) expire|no expiration"),
    _detail("price or fee",r"how much(?! (?:extra time|time|walking|notice|weight|space|room|luggage|baggage|longer|earlier|faster|later))|"
            r"(?:the |a |what )(?:price|cost|fee|fare) (?:of|for|to|should|is)|"
            r"costs?\?|free of charge|surcharge|extra (?:fee|charge)|at no (?:extra )?(?:cost|charge)|discount|reduce the price",
            _PRICE + r"|(?:surcharge|discount) (?:applies|of)|no (?:surcharge|discount)",True),
    _detail("deposit",r"deposits?|security bond",r"deposits?|security bond"),
    _detail("refund or payout",r"refund(?:ed|able|s)?|paid (?:out|back)|money back|cash back|reimburs\w+",
            r"refund\w*|paid (?:out|back)|money back|cash back|reimburs\w*|return (?:the |your )?(?:balance|money)"),
    _detail("booking policy",r"(?:book|reserve|prebook|reservation|booking)(?! office)",
            r"book(?:ings?|ed)?|reserv(?:e|ed|ations?)|first come|walk[ -]?ins?|pre[ -]?arrange|appointment|call ahead",True),
    _detail("payment by card",r"bank cards?|debit cards?|credit cards?|pay (?:by|with) (?:a )?card",
            r"bank cards?|debit|credit card|contactless|cash only|card only|pay by card|card payments?"),
    _detail("pass transfer rules",r"share .{0,25}(?:pass|ticket)|(?:pass|ticket).{0,35}(?:share|transferable|someone else)",
            r"non[ -]?transferable|transferable|share[d]?|named (?:holder|passenger)|personal use|holder only|cannot be transferred"),
    _detail("rental availability",r"hire|rent(?:al|ing|ed|s)?",r"hir(?:e|ing)|rent\w*|cycle[ -]?share|bike[ -]?share",True),
    _detail("storage or lockers",r"(?:luggage|baggage|bags?|bike|bicycle|cycle) (?:lockers?|storage)|"
            r"(?:store|leave|lock up) .{0,18}(?:luggage|bags?|baggage|bike|bicycle)",
            r"storage|lockers?|left (?:luggage|baggage)|stores?|racks?|stow\w*",True),
    _detail("shelter",r"shelter\w*|covered (?:stop|waiting|space)|protection from (?:rain|weather)",
            r"shelter\w*|covered|canopy|indoors?|uncovered|out in the open"),
    _detail("lost property",r"lost (?:and found|property|items?)|left behind",r"lost (?:and found|property|items?)|found (?:items?|property)"),
    _detail("waiting position",r"where .{0,38}(?:stand|wait|queue)",
            r"wait|queue|stand|(?:stay|remain|keep) (?:clear|behind|by|away|to|on)|board(?:s)?|stop|depart\w*|from (?:stand|gate|bay)"),
    _detail("accessible vehicle",r"(?:bus|train|coach|tram|departures?|services?|ferries).{0,62}"
            r"(?:wheelchair[ -]accessible|accessible to wheelchairs|low[ -]floor)",
            r"(?:wheelchair|step[ -]free|accessible|low[ -]floor|boarding ramp|level access)"),
    _detail("accepted ticket format",r"(?:photo|screenshot|digital copy|photocopy|scan) of .{0,25}(?:pass|ticket)|"
            r"(?:pass|ticket) (?:screenshot|photocopy)",r"photo\w*|screenshot|digital cop\w+|original (?:pass|ticket)|print(?:out|ed)"),
    _detail("vehicle parking",r"park(?:ing)? (?:my |a |our |their )?(?:car|van|vehicle)|"
            r"leave (?:my |a |our |their )?(?:cars?|vans?|vehicles?)",
            r"(?:car park|garage|parking|park (?:a |your )?car)"),
    _detail("scooter policy",r"scooters?",r"scooters?|powered (?:vehicles|devices)|mobility (?:devices|aids)"),
)

# Restrict easily confused details, e.g. a child's fare is no evidence for a dog fee.
_TOPICS = tuple(_words(p) for p in (
    r"dogs?|pets?|cats?|animals?", r"bikes?|bicycles?|cycles?|cycling", r"scooters?",
    r"bags?|luggage|baggage|suitcases?", r"wheelchairs?|power chairs?", r"ramp|boarding plates?",
    r"shuttles?|minibus(?:es)?", r"express", r"group (?:pass\w*|tickets?)",
    r"children|child|preschoolers?|kids?|under (?:five|six|seven|\d+)",
    r"replac\w*|exchang\w*|swap\w*|damaged|cracked", r"park\w*|cars?|garage",
    r"(?:buses|bus|coaches|coach)", r"ferr(?:y|ies)|boats?|sailing", r"trains?|rail", r"lift|elevators?",
))
_UNIT = _words(r"(?:lift|elevator)\s+(?:no\.?\s*)?([a-z]?\d+[a-z]?)|([a-z]\d{1,4})")
_FACILITIES = tuple(_words(p) for p in (r"booth|counter|sales window|ticket (?:office|window)",
                                       r"renew\w*", r"inspection|repair\w*", r"toilet|restroom|washroom"))
_DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_TIME_WORDS = _words(r"what time|how (?:late|early)|clock time|(?:opening|closing|departure) times?|"
                     r"earliest time|by when|cut[ -]?off|when")


def _time_context(query):
    # Scope the clock request to its own clause, not the passenger in another question.
    clock = _TIME_WORDS.search(query)
    if not clock:
        return query
    clause = re.split(r"[,?.;]|\band (?:when|where|why|who|how|what|which)\b", query[clock.start():], maxsplit=1)[0]
    return clause if any(t.search(clause) for t in _TOPICS) else query


def _schedule_matches(context, sentence):
    for facility in _FACILITIES:
        if facility.search(context) and not facility.search(sentence):
            return False
    if "in person" in context and "online" in sentence and "in person" not in sentence:
        return False
    for i,day in enumerate(_DAYS):
        if day in context and day not in sentence:
            if any(d in sentence for d in _DAYS) or ("weekday" if i>=5 else "weekend") in sentence:
                return False
    if ("last" in context or "final" in context) and "first" in sentence and "last" not in sentence:
        return False
    return True


@dataclass(frozen=True)
class Check:
    cues: dict[str, tuple[str, ...]]
    missing: tuple[str, ...]
    outside: tuple[str, ...]

    @property
    def action(self):
        if self.missing:
            return "ask"
        return "expand" if self.outside else "review"


def assess(question, active, selected):
    """Check all active lines at one station, then see what the selected lines omit.

    Inputs are plain English text and opaque line IDs. No rank scores, station names or key.
    Callers must pass a snapshot of the current draft and preserve the original review token.
    """
    query = _normalize(question)
    selected = set(selected)
    if not isinstance(active, dict) or not selected <= active.keys():
        raise ValueError("Select current lines only")
    docs = {k: _normalize(v) for k, v in active.items()}
    units = {a or b for a, b in _UNIT.findall(query)}
    cues, missing, outside = {}, [], []
    for rule in _RULES:
        if not rule.question.search(query):
            continue
        if rule.label == "size or clearance" and "how many" in query and "fit" in query:
            continue
        is_time = rule.label == "time of day"
        context = _time_context(query) if is_time else query
        subject = next((p for p in _TOPICS if p.search(context)), None)

        def relevant(sentence):
            if rule.scoped and subject and not subject.search(sentence):
                return False
            if is_time and not _schedule_matches(context, sentence):
                return False
            if units and rule.label in {"size or clearance","weight limit","capacity","date","time of day"}:
                if not units.intersection(a or b for a, b in _UNIT.findall(sentence)):
                    return False
            return rule.marker.search(sentence)

        matches = tuple(k for k, text in docs.items() if relevant(text))
        cues[rule.label] = matches
        if not matches:
            missing.append(rule.label)
        elif not selected.intersection(matches):
            outside.append(rule.label)
    return Check(cues, tuple(missing), tuple(outside))
