"""Check answer form, equivalence and policy meaning. Never rewrite a source or clear an editor hold."""
import re

from evidence_chain import recognize, separate
from evidence_scope import normal
from passage_support import Decision, LEAD, applicable
from single_passage import verify, POLAR


def words(pattern):
    return re.compile(r"\b(?:" + pattern + r")\b")


# Near synonyms are topical anchors, never authorizations. Keep powered and assisted travel separate.
FAMILIES = {
    "stroller": r"strollers?|pushchairs?|push chairs?|prams?|baby carriages?",
    "toilet": r"restrooms?|rest rooms?|washrooms?|toilets?|lavator(?:y|ies)|bathrooms?|wcs?",
    "luggage": r"luggage|baggage|suitcases?|bags?",
    "bicycle": r"bicycles?|bikes?",
    "wheelchair": r"wheelchairs?|wheel chairs?",
    "lift": r"elevators?|(?:passenger |platform )?lifts?",
    "dog": r"(?<!hot )dogs?|canines?",
    "pet": r"pets?|domestic animals?",
    "parking": r"parking|car parks?|park my car|park our car",
    "child": r"children|child|kids?|youngsters?",
    "cash": r"cash|banknotes?|paper money",
    "card": r"credit cards?|debit cards?|bank cards?|payment cards?",
    "reservation": r"reservations?|reserv(?:e|ing|ed)|book(?:ing|ings|ed)?|pre[- ]?book(?:ing|ed)?",
    "refund": r"refund(?:able|ed|s)?|reimburse(?:ment|d)?|money back",
    "fare": r"fares?|prices?|costs?|fees?|charges?|how much (?:is|does|do|will)",
    "internet": r"wi[- ]?fi|internet access|wireless internet",
    "food": r"food|meals?|snacks?|refreshments?",
    "drinks": r"drinks?|beverages?",
    "smoking": r"smok(?:ing|e)|cigarettes?",
    "schedule": r"timetables?|schedules?|departure times?",
    "weather": r"weather|rain(?:ing)?|storms?",
}
LEXICON = {name: words(pattern) for name, pattern in FAMILIES.items()}
OBJECTS = set("stroller toilet luggage bicycle wheelchair dog pet internet food drinks smoking".split())
FACILITY = {"toilet", "internet"}
LIMITED = words(r"service|assistance|guide|emotional support|trained|electric|powered|motorized|motorised|"
                r"e-bikes?|tandem|folding|foldable|oversized|large|small|special|free|additional|extra|own")
BRING = words(r"bring|carry|take|travel with|allowed|permitted|welcome|accepted")
AVAILABILITY = words(r"have|has|provide|offer|available|on[- ]?board|equipped|there")
REQUEST = words(r"call|email|contact|enquire|inquire|ask|check with|see our|visit|let us know|request")
REFERRAL = words(r"(?:please |must |should )?(?:call|contact|email|check with|ask|enquire|inquire)\b"
                 r"[^.!?]{0,80}\b(?:availability|whether|if|to confirm|to discuss|to request|to arrange)")
FACT = words(r"yes|no|all|every|equipped|we (?:have|offer|provide)|there (?:is|are)|"
             r"(?:is|are) (?:not )?(?:available|accessible|permitted|allowed)|cannot|unable|must be")
POLICY = words(r"allowed|permitted|accepted|prohibited|forbidden|welcome|must|cannot|not allowed|"
               r"not permitted|may not|not accepted|not be brought|may bring|can bring|can take|may carry")
QUALIFIER = words(r"unless|except|if|whether|before|after|when|without|during|price|cost|fee|charge|many|"
                  r"maximum|limit|require|need|book|reserve|where|why|time|how|what|with a|rent|hire")
COST = words(r"how much (?:is|are|will|does|do)|what (?:does|will|is|are).{0,25}\b(?:cost|fare|price|fee)s?|"
             r"(?:is there|do you charge) (?:an? )?(?:extra |additional |admission )?(?:charge|fee)")
AMOUNT = re.compile(r"[$€£¥₹]|\d|\b(?:free|complimentary|no|yes|included|varies|depends|vary|rates?|"
                    r"charges?|prices?|fees?|fares?|costs?|pay|surcharges?|discounts?|pricing)\b")
TIME = words(r"when (?:does|do|will|is|are|can|should)|what time|(?:operating|opening|business) hours")
WHEN = re.compile(r"\d|\b(?:early|earlier|late|later|upon|once|while|always|never|every|daily|weekdays?|"
                  r"weekends?|before|after|advance|prior|times?|minutes?|hours?|days?|weeks?|months?|"
                  r"period|season|schedule|timetable|morning|noon|evening|soon|immediately|until|during)\b")
SUBJECT = words(r"wheelchairs?|bikes?|bicycles?|strollers?|pushchairs?|pets?|luggage|baggage|toilets?|"
                r"restrooms?|bathrooms?|washrooms?|wi[- ]?fi|parking|car parks?|refunds?|smoking")


def concepts(text):
    return {name for name, pattern in LEXICON.items() if pattern.search(text)}


def guard(q, t, support, topic, direct):
    """Return a review reason only. Do not select the next best line when a check fails."""
    if (words(r"sell|buy|purchase|for sale|served|service available").search(q)
            and concepts(q) & {"food", "drinks"} and words(r"bring|carry|own").search(t)
            and not words(r"sell|sold|purchase|buy|provide|offer|sale|serve|available|shop|kiosk|bar").search(t)):
        return "carrying_is_not_sale"
    if COST.search(q) and not AMOUNT.search(t):
        return "missing_price"
    if TIME.search(q) and not WHEN.search(t) and direct <= LEAD:
        return "missing_time"
    if (SUBJECT.search(q) and not (concepts(q) & concepts(t))
            and topic < .65 and direct < 0 and support < 0):
        return "different_subject"
    if (POLAR.match(q) and AVAILABILITY.search(q) and REFERRAL.match(t)
            and not FACT.search(t) and len(t.split()) <= 35):
        return "request_only"
    if (support < -LEAD and topic < .60 and direct < 0 and not words(
            r"where|location|address|directions?|pick[- ]?up|drop[- ]?off").search(q)):
        return "weak_alone"
    if (words(r"how many").search(q) and not re.search(
            r"\d|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|none|no|unlimited|varies|depends|any)\b", t)):
        return "missing_number"
    if (words(r"when (?:and|&) where|where (?:and|&) when").search(q)
            and not words(r"at|in|by|from|on|near|outside|inside|behind|location|opposite").search(t)):
        return "missing_place"
    return None


def implication(q, t):
    """Recognize a bounded answer in its own clause, even when the nouns differ."""
    categories = concepts(q)
    if (not POLAR.match(q) or q.count("?") > 1 or len(q.split()) > 16
            or words(r"and|or|but|without|group|guarantee|always|accessible|near|outside").search(q)
            or words(r"why|how|which|where|whose|who").search(q)):
        return None
    if words(r"need(?:ed)?|required|mandatory|have to|must|necessary").search(q) and (
            categories == {"reservation"} and not words(r"if|for|before|after|when|who|why|how").search(q)):
        # A permitted walk-up purchase answers an advance-booking requirement indirectly.
        for clause in re.split(r"[.;!?\n]", t):
            if (words(r"(?:you (?:can|may)|welcome to) (?:buy|purchase|pay|book)|walk[- ]?ups? (?:are )?welcome").search(clause)
                    and words(r"day of|on arrival|at (?:the )?(?:door|station|pier|depot|counter|window|dock)|walk[- ]?ups?").search(clause)
                    and not words(r"must|unless|except|only|if|not|cannot|required|without|online").search(t)):
                return "alternative_transaction"
    if (categories in ({"food"}, {"drinks"}) and words(r"sell|buy|purchase|for sale").search(q)
            and not words(r"when|if|after|before|special|free|meal plan").search(q)):
        name = next(iter(categories))
        for clause in re.split(r"[.;!?\n]", t):
            if (LEXICON[name].search(clause) and words(r"sell|sold|for sale|available for purchase|can buy|in (?:the |our )?(?:[a-z]+ ){0,2}(?:shop|store|kiosk)").search(clause)
                    and not REQUEST.search(clause) and not words(r"bring|packed|outside|from home").search(clause)):
                return "sale_policy"
    if (len(categories) != 1 or QUALIFIER.search(q) or LIMITED.search(q)
            or len(q.split()) > 13 or words(r"and|or").search(q)):
        return None
    kind = next(iter(categories))
    if kind not in OBJECTS:
        return None
    for clause in re.split(r"[.;!?\n]", t):
        if not LEXICON[kind].search(clause) or len(clause.split()) > 32:
            continue
        if (REQUEST.search(clause) or words(r"if|whether|check|confirm|unsure|cannot guarantee|may be|subject to|might|could|ask|rental|repair|rent|hire|deposit|fee").search(clause)
                or (kind not in FACILITY and concepts(clause) & (OBJECTS - {kind}))):
            continue
        if kind in FACILITY and AVAILABILITY.search(q) and not BRING.search(q):
            if words(r"near|nearby|at the station|terminal|at the pier").search(clause) and words(
                    r"on[- ]?board|on the").search(q):
                continue
            if words(r"equipped with|available|have|has|provide|offer|there is|there are|no").search(clause):
                return "facility_policy"
        if (BRING.search(q) and POLICY.search(clause) and kind not in FACILITY
                and not words(r"must (?:buy|pay|book|call|reserve)|not guaranteed|no guarantee").search(clause)):
            return "carriage_policy"
    return None


def evaluate(question, lines, scores, margins, checks, topics):
    prior = recognize(question, lines, scores, margins, checks, topics)
    q = normal(question)
    if prior.line is not None:
        k = prior.line
        evidence = verify(question, lines[k], scores[k], margins[k], checks[k])
        reason = guard(q, normal(lines[k]), evidence.support, topics[k], checks[k])
        return Decision("abstain", basis=reason) if reason else prior
    if separate(question).parts:
        return prior
    choices = []
    for k, passage in lines.items():
        match = implication(q, normal(passage))
        if match and applicable(question, passage) and not guard(q, normal(passage), 0, topics[k], checks[k]):
            choices.append(Decision("inspect", k, match))
    return choices[0] if len(choices) == 1 else prior
