"""Select candidate bulletin lines for inspection, never evidence for a hold.

Use the whole station-filtered hit list. Pinecone order resolves ties, but a
high rank is insufficient if the line cannot support the requested topic.
"""
from itertools import combinations
import re


# Normalize phrases before single words. Both sides use the same vocabulary.
# Keep open-class terms (including place names and numbers) for literal matching.
_ALIASES = {
    'clear': r'keep(?:ing)? (?:away|back)|stay (?:away|back)|stand back|'
             r'(?:do not|don t|shouldn t|should not) stand|unobstructed|unblocked|clear of obstructions',
    'entrance': r'way (?:in|into)|entrances|entry|enter(?:ing)?|doorway',
    'exit': r'way out|(?:get(?:ting)?|go(?:ing)?|head(?:ing)?) (?:off|out)|'
            r'exit(?:ing|s)?|leav(?:e|ing)(?! .*\b(?:clear|unobstructed|open)\b)',
    'transfer': r'(?:change|changing|switch|switching) (?:trains?|lines?|services?)|'
                r'transfers?|interchange',
    'return': r'(?:way|trip|journey|ride) back|return(?:ing| leg)?|round trip',
    'boundary': r'(?:fare|ticket) (?:gates?|barriers?)|turnstiles?',
    'unpaid': r'(?:before|outside) (?:the )?boundary|unpaid',
    'paid': r'(?:after|inside|past|beyond) (?:the )?boundary|paid',
    'garage': r'car parks?|parked (?:cars?|vehicles?)|parking(?: (?:lot|structure|garage))?|'
              r'(?:back|return) to (?:my |the |their |your )?(?:cars?|vehicles?)|garages?',
    'lift': r'elevators?|lifts?',
    'accessible': r'step free|without (?:the |using )?stairs|avoid(?:ing)? stairs|'
                  r'wheelchair (?:access|accessible)|barrier free|accessible',
    'board': r'get(?:ting)? on|board(?:ing)?|aboard',
    'fare': r'(?:cost|price) of (?:a |the )?tickets?|ticket prices?|tickets?|fares?',
    'help': r'assist(?:ance)?|ask(?:ing)?|helps?|advice on|[ei]nquir(?:y|ies)|'
            r'support|questions?|talk to|speak to',
    'machine': r'kiosks?|machines?|vending machines?',
    'card': r'cards?',
    'payment': r'pay(?:ing|ment)?|buy(?:ing)?|purchase|accept(?:ed|s)?',
    'destination': r'headed|destinations?(?: sign)?|final stop|terminus|bound for',
    'alternative': r'back ?ups?|alternat(?:e|ives?)|spare|fallback|(?:other|second) option',
    'connection': r'connect(?:s|ion|ing)?|link(?:s|ing)?',
    'desk': r'(?:(?:customer )?service|information) (?:desk|counter)|help desk',
    'trip': r'journeys?|rides?|trips?|travel',
    'edge': r'edges?|tracks?',
    'platform': r'platforms?',
    'lobby': r'lobbies|halls?|concourse',
    'train': r'trains?',
    'safety': r'warning|caution|safety',
    'east': r'eastern',
    'west': r'western',
    'north': r'northern',
    'south': r'southern',
}
_PHRASES = [(term, re.compile(r'\b(?:' + pattern + r')\b'))
            for term, pattern in _ALIASES.items()]

# These words describe the editorial task or supply context. They cannot
# establish a match by themselves. A street name, for example, still matters.
_FILLER = set("""a about after against all also am an and any are as at be been before
between both by can could did do does during each else for from get getting have how
i if in into is it its me my of on onto or our out please should some someone still
than that the their there these they this to up us via was we what where which who
why with would you your along around back down here much through while without
advice advise advised affected alert appearing arriving bulletin changing check coming confirm
cover covers describe detour direct directs direction directions distinguish draft explicitly
find give drivers go goes going heading information instruction instructions involving keep
keeping lead leads leave leaving listed locate look mention mentions name names need notice
people passenger passengers pull reach reaches recommend recommended rely reminder review rider
riders search send sending sends serve serving sets show station suggested take takes taking
tell text told toward towards use users using waiting want way wording""".split())
_CONTEXT = {'access', 'end', 'route', 'side', 'sides', 'street', 'trip'}


def _terms(text, *, query=False):
    plain = ' '.join(re.findall(r'[a-z]+|[0-9]+', text.lower()))
    normalized = plain
    for term, pattern in _PHRASES:
        normalized = pattern.sub(term, normalized)
    terms = set(normalized.split()) - _FILLER

    if 'entrance' in terms and 'open' in terms and re.search(r'\bkeep(?:ing)?\b', plain):
        terms.remove('open')
        terms.add('clear')
    if re.search(r'\b(?:extra|additional|more) time\b|\b(?:longer|buffer|padding)\b', plain):
        terms.difference_update(('allow', 'budget', 'little', 'extra', 'additional', 'more',
                                 'time', 'longer', 'buffer', 'padding'))
        terms.add('extra time')

    # Expand only the indexed text. An accessibility question can surface
    # lift directions, but a request for a lift still needs a lift.
    if not query:
        if 'lift' in terms:
            terms.add('accessible')
        if terms & {'lift', 'entrance', 'exit', 'board', 'connection'}:
            terms.add('access')
        if terms & {'paid', 'unpaid'}:
            terms.add('boundary')
        if 'board' in terms:
            terms.add('entrance')
        if 'clear' in terms:
            terms.add('safety')
        if any(t.isdigit() for t in terms):
            terms.add('number')
        return terms

    # Distinguish an actual price request from a question about who can help.
    if 'help' not in terms and re.search(r'\b(?:cost|price|rate|fee|how much)\b', plain):
        terms.add('price')
    if re.search(r'\bhow (?:many|long|far|late|often)\b', plain):
        terms.add('quantity')
    # An editor may ask for the direction affected by an outage, even though
    # that line cannot establish the outage or say when service will resume.
    if re.search(r'\b(?:affected|directions?|route|mentions?|instructions?)\b', plain):
        terms.difference_update(('closure', 'outage', 'closed'))
    if re.search(r'\b(?:names?|mentions?|wording|explicitly)\b', plain):
        terms.discard('line')
    return terms


def _complete(query, docs, hits):
    """Return at most two lines, with shared terms rather than inferred answers."""
    asked = _terms(query, query=True)
    required = asked - _CONTEXT
    if not required:
        return []
    candidates = []
    for key in dict.fromkeys(hit['id'] for hit in hits):
        shared = asked & _terms(docs[key]['text'])
        if shared & required:
            candidates.append((key, shared))

    # Prefer a complete match on a single line. Only combine partial matches
    # for explicit multipart requests. Don't combine two lines to manufacture
    # an answer about one specific numbered asset.
    multiple = re.search(r'\b(?:both|each|and|or)\b', query.lower())
    options = [(row,) for row in candidates if required <= row[1]]
    if multiple and not any(t.isdigit() for t in asked):
        # If specific names qualify a compound request, each line needs at
        # least one such anchor. A generic match for "exit" is insufficient.
        qualifiers = required - _ALIASES.keys() - {'extra time'}
        for first, second in combinations(candidates, 2):
            if qualifiers and not (first[1] & qualifiers and second[1] & qualifiers):
                continue
            if required <= first[1] | second[1]:
                options.append((first, second))
    if not options:
        return []
    best = max(options, key=lambda group: sum(len(shared) for _, shared in group))
    return [{'id': key, 'evidence': sorted(shared)} for key, shared in best]


# If a question asks for an absent attribute, similar place names are misleading.
# Retain a way for editors to inspect raw hits separately. No auto-clearance.
_DETAIL = re.compile(
    r"\b(?:how (?:many|much (?!time)|far|wide|tall|long|late|often)|(?:what|which) (?:side|floor|level|day|date|time)|"
    r"when|weekends?|hours?|overnight|capacity|fees?|rates?|width|height|clearance|weight|"
    r"reopen\w*|resum\w*|restor\w*|currently|operation\w*|out of service|breaks? down|"
    r"closed|broken|outage|blank|delay\w*|status|schedule\w*|duration|distance|"
    r"polic\w*|allowed|available|bicycles?|bikes?|pets?|luggage|restrooms?|toilets?|wi ?fi|"
    r"cash|coins?|phone|contact|refunds?|restrictions?|lost|shuttle|replacement bus)\b")
_VIEW = re.compile(r'\b(?:both|each|every|all|and|or|which (?:lines|directions|instructions|lifts|elevators))\b')
_EXTRA = {'numbered':'number', 'numbers':'number', 'warning':'safety', 'warnings':'safety',
          'timing':'extra time', 'sign':'destination', 'steps':'accessible',
          'home':'return','streets':'street','transferring':'transfer'}
_PLACE = {'lobby','platform','garage','street','busway','courtyard','entrance','drive'}
_ATTRIBUTES = {'unpaid','paid','cash','debit','credit','card','bike','stroller',
               'outside','inside','weekdays','stairs','hours','pets','toilet'}


def revised(query, docs, hits):
    """Match complete requests first, then project editorial queries onto draft concepts."""
    plain=' '.join(re.findall(r'[a-z]+|[0-9]+',query.lower()))
    if re.search(r'\b(?:which|what) side\b',plain) and 'both' not in plain:
        return []
    exact=_complete(query,docs,hits)
    if exact:
        return exact
    if _DETAIL.search(plain):
        return []

    asked=_terms(query,query=True)
    by_id={r['id']:_terms(docs[r['id']]['text']) for r in hits}
    known=set().union(*by_id.values())
    if not known:
        return []
    concepts={_EXTRA.get(term,term) for term in asked}
    if re.search(r'\b(?:avoid|without) (?:the )?(?:stairs|steps)\b',plain):
        concepts.difference_update({'stairs','stroller'})
        concepts.add('accessible')
    if re.search(r'\b(?:time to allow|how much time|plan ahead|allowance)\b',plain):
        concepts.discard('price')
        concepts.add('extra time')
    if 'street' in plain and 'street' in known:
        concepts.add('street')
    if 'price' in concepts or (concepts & _ATTRIBUTES)-known:
        return []
    if 'payment' in concepts and (concepts & _PLACE):
        return []
    if 'machine' in concepts and 'lobby' in concepts:
        return []
    if 'number' in concepts and re.search(r'\b(?:instead of|without|rather than) (?:an? )?(?:lift |elevator )?number',plain):
        concepts.discard('number')
        by_id={k:v for k,v in by_id.items() if 'number' not in v}
    if 'destination' in concepts and 'lift' in concepts:
        for terms in by_id.values():
            if 'lift' in terms and terms & _PLACE:
                terms.add('destination')
    if 'lift' in concepts and re.search(r'\b(?:without|no|doesn t|not)\b.*\b(?:saying|destination|where|specifying)\b',plain):
        by_id={k:v for k,v in by_id.items() if not (v & _PLACE)}

    # Require explicit tags for known subjects. An editorial request may use
    # a lot of prose which will never occur in the short candidate itself.
    required=(concepts & known)-{'access','trip','end','side','sides','route'}
    if 'destination' in concepts and 'lift' in concepts:
        required.add('destination')
    required.update(t for t in concepts if t.isdigit())
    if 'number' in concepts and 'lift' in concepts:
        required.add('number')
    if not required or required=={'number'}:
        return []
    if re.search(r'\b(?:between|direct|from .* to)\b',plain) and not re.search(r'\bboth\b',plain):
        plural=False
    else:
        plural=bool(_VIEW.search(plain))
    digits={t for t in required if t.isdigit()}
    anchored=[(k,v & required) for k,v in by_id.items() if v & required and digits<=v]
    single=[(pair,) for pair in anchored if required<=pair[1]]
    options=single[:]
    if plural:
        for a,b in combinations(anchored,2):
            if required<=a[1]|b[1] and (a[1]==b[1] or (a[1]-b[1] and b[1]-a[1])):
                # Do not combine independent facts about two different locations.
                if 'street' in required and ('street' not in a[1] or 'street' not in b[1]):
                    continue
                names=required-(_ALIASES.keys()|_PLACE|{'extra time','number','street'})
                if names and not (a[1]&names and b[1]&names):
                    continue
                options.append((a,b))
    if not options:
        return []
    best=max(options,key=lambda pairs:sum(len(terms) for _,terms in pairs))
    return [dict(id=k,evidence=sorted(tags)) for k,tags in best]


# Distinguish precise attributes from a broad location or service mention.
# These are query constraints, never passenger directions or schedule facts.
_SPECIFIC = (
    (r"\b(?:which|what) (?:end|side|corner|level|floor)\b|\bwhere (?:in|inside|within) ",
     r"\b(?:north|east|south|west|upper|lower|level|floor|corner|side|unpaid|paid)\b"),
    (r"\b(?:replace[sd]?|replacing|replacement for)\b", r"\breplac\w*\b"),
    (r"\b(?:another|second|additional|extra) (?:fare|ticket|charge)\b",
     r"\b(?:another|second|additional|extra) (?:fare|ticket|charge)\b"),
)
_PARTS = re.compile(r"\s+and\s+(?=(?:where|what|how|who|which|when|getting (?:in|out)|the separate)\b)", re.I)


def pre_transfer(query, docs, hits):
    """Offer up to two supported leads. Retain the entire original list separately."""
    plain=' '.join(re.findall(r'[a-z]+|[0-9]+',query.lower()))
    for request,attribute in _SPECIFIC:
        if re.search(request,plain):
            hits=[h for h in hits if re.search(attribute, docs[h["id"]]["text"],re.I)]
    if not hits:
        return []
    chosen=revised(query,docs,hits)
    # Different questions in the same request can concern different locations.
    # Require support for both parts before substituting the combined result.
    parts=_PARTS.split(query,maxsplit=1)
    if len(parts)==2 and len(chosen)<2:
        groups=[]
        for part in parts:
            part=re.sub(r"\bgetting in\b","entrance",part,flags=re.I)
            part=re.sub(r"\b(?:to )?catch a bus\b","busway",part,flags=re.I)
            part=re.sub(r"\b(?:by car|in a car)\b","garage",part,flags=re.I)
            group=revised(part,docs,hits)
            if group:
                groups.append(group[0])
        if len(groups)==2 and groups[0]["id"]!=groups[1]["id"]:
            return groups
    # In a question asking which object a caution concerns, only return
    # candidate lines containing the caution itself.
    if re.search(r"\b(?:clear|warning|caution)\b.*\bor\b",plain):
        chosen=[r for r in chosen if 'clear' in _terms(docs[r['id']]['text'])]
    return chosen


# Separate unsupported factual constraints from broader topical overlap.
# A sentence about a place does not establish a measurement, service time,
# accessibility capacity or relative position of a particular door.
_FACT_GUARDS = [
    (r"\b(?:at once|fit|hold|accommodate|room for|capacity|how many people)\b",
     r"\b(?:capacity|room for|fit|hold|accommodate)\b"),
    (r"\b(?:before|after|until|during) (?:the )?(?:last|first|final|late|early|evening|morning|night|peak)\b",
     r"\b(?:hours?|am|pm|first train|last train|overnight|24 hours)\b"),
    (r"\b(?:closest|nearest|shortest|furthest|which door|what door|distance|how close)\b",
     r"\b(?:closest|nearest|shortest|furthest|door|metres?|feet|miles?)\b"),
    (r"\b(?:phone number|e ?mail|call|opening|closing|staffed|contact number)\b",
     r"\b(?:phone|e ?mail|call|opens?|closes?|staffed|contact)\b"),
    (r"\b(?:refund|discount|pass valid|cash|coins?|contactless|tap|mobile wallet|apple pay|google pay)\b",
     r"\b(?:refund|discount|pass valid|cash|coins?|contactless|tap|mobile wallet|apple pay|google pay)\b"),
]
_GUARDS = [(re.compile(need), re.compile(support, re.I)) for need, support in _FACT_GUARDS]
_PARTITION = re.compile(
    r"\s+and\s+(?=(?:which|where|how|what|who|the separate|the (?:note|instruction|payment)|one to)\b)"
)


def _paraphrase(text):
    """Express editorial intent in the same vocabulary as the draft lines."""
    text = re.sub(r"\b(?:boarding area|train platform)\b", "platform", text)
    text = re.sub(r"\bavoids (?:the )?(?:steps|stairs)\b", "step free", text)
    text = re.sub(r"\b(?:blocking access|no obstructions|free of obstructions)\b", "clear", text)
    text = re.sub(r"\b(?:two sides|either side)\b", "both sides", text)
    text = re.sub(r"\b(?:scheduling advice|time management|time planning)\b", "extra time", text)
    if re.search(r"\b(?:how long to (?:allow|set aside|budget)|how much time (?:to |should .{1,15} )?(?:set aside|budget))\b", text):
        if not re.search(r"\b(?:exact|minutes?|hours?|how many|cost)\b", text):
            text = re.sub(r"\b(?:how long|when)\b", "extra time", text)
            text = re.sub(r"\b(?:depart|leave)\b", "", text)
    if re.search(r"\b(?:where|which way) (?:it|the train) (?:s |is )?(?:headed|going)\b", text):
        text = re.sub(r"\b(?:getting on|boarding)\b", "", text) + " train destination"
    # Which of two tasks applies to a particular ID? Don't require a draft to
    # tell the reader to both board AND exit via that same lift.
    if re.search(r"\b\d+\b", text):
        text = re.sub(r"\b(?:getting on|boarding|entry) or (?:getting off|exiting|exit)\b", "", text)
    if re.search(r"\bboth directions\b", text) and re.search(r"\b(?:parking|garage|car park)\b", text):
        text = re.sub(r"\b(?:back )?into (?:the )?(?:station )?lobby\b", "", text)
    return text


def select(query, docs, hits):
    """Pick inspection leads. Never suppress access to the underlying ranks."""
    plain = " ".join(re.findall(r"[a-z]+|[0-9]+", query.lower()))
    for need, support in _GUARDS:
        if need.search(plain):
            hits = [h for h in hits if support.search(docs[h["id"]]["text"])]
    if not hits:
        return []
    normalized = _paraphrase(plain)
    chosen = pre_transfer(normalized, docs, hits)
    if len(chosen) == 2:
        return chosen
    # Try related parts separately. Test the requested detail on each part.
    # Refuse to combine independent lines as proof of a connecting route.
    parts = _PARTITION.split(normalized, maxsplit=1)
    if len(parts) == 2 and not re.search(r"\b(?:between|direct|without|instead of)\b", normalized):
        groups = [pre_transfer(part, docs, hits) for part in parts]
        if all(groups) and groups[0][0]["id"] != groups[1][0]["id"]:
            return [group[0] for group in groups]
    return chosen
