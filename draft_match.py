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


def select(query, docs, hits):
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
