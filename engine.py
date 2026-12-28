"""Audit time-bounded English elevator instructions. No routing or publication."""
import re
from collections import defaultdict

# The timepoints select observations, never outcomes. All values are POSIX seconds.
CASES = {
    'maverick': dict(name='Maverick', line='Blue', times=[1770372122,1770372300,1770382800,1770390900]),
    'wonderland': dict(name='Wonderland', line='Blue', times=[1769251380,1769251500,1769258700,1769327700]),
    'assembly': dict(name='Assembly', line='Orange', times=[1772299578,1772299800,1772306790,1772351700]),
    'quincy-adams': dict(name='Quincy Adams', line='Red', times=[1773750915,1773751200,1773758180,1773816900]),
    'chinatown': dict(name='Chinatown', line='Orange', times=[1760521200,1760521800,1760529000,1760562700])
}
# Curated local geography. Only used for candidate retrieval, never to infer a closure.
ALIASES = {
    'maverick': {'965':['maverick square','maverick sq','busway'], '966':['lewis courtyard']},
    'assembly': {'716':['foley street','foley st'], '719':['revolution drive','revolution dr']},
    'quincy-adams': {'806':['garage lift','garage elevator'], '807':['garage lift','garage elevator']},
    'chinatown': {'891':['franklin street','franklin st'], '876':['essex st and washington st']}
}
SINGLE = re.compile(r'\b(?:elevator|lift|elv|elev)s?\.?\s*#?\s*(\d{2,5})\b',re.I)
REF = re.compile(r'\b(?:elevator|lift|elv|elev)s?\.?\s*#?\s*(\d{2,5}\b(?:\s*(?:,|/|&|\band\b|\bor\b)\s*(?:and\s+|or\s+)?#?\d{2,5}\b)*)',re.I)
HEADING = re.compile(r'\bto\s+(exit|board|enter|transfer)(?:\s+(?:the\s+)?[\w-]+(?:\s+[\w-]+){0,3}\s+line)?\s*[:,]',re.I)
NEGATE = re.compile(r"\b(?:do\s+not|don['’]t|cannot|can['’]t|must\s+not|avoid|never|unable\s+to|instead\s+of|rather\s+than|except)\b",re.I)
BOUNDARY = re.compile(r'[.!?;]|(?:,|[–—]|\band\b|\bbut\b)\s*(?=(?:instead\s+)?(?:use|take|board|exit|enter|go)\b)',re.I)
NEGATIVE = re.compile(r'^\s*(?:(?:is|are|remains?|will\s+be|was|were|also|currently|temporarily|both|still)\s+)*(?:unavailable|out\s+of\s+service|closed|down|not\s+(?:working|available)|out\s+of\s+order)\b',re.I)
EXCLUDED = re.compile(r'\b(?:instead of|rather than|not|except)\s+(?:the\s+)?$',re.I)

def references(text):
    """Yield directed references and their exact evidence spans, preserving alternatives."""
    text = text or ''
    for m in REF.finditer(text):
        left=text[:m.start()]
        # A new imperative can reverse an earlier prohibition within one sentence.
        clause=BOUNDARY.split(left)[-1]
        if NEGATE.search(clause) or EXCLUDED.search(clause) or NEGATIVE.search(text[m.end():]):
            continue
        purpose='access'
        for part in HEADING.finditer(left):
            purpose=part[1].lower()
        for number in re.finditer(r'\d{2,5}',m[1]):
            offset=m.start(1)+number.start()
            yield {'to':number[0], 'use':purpose,'offset':offset,'length':len(number[0])}

def snapshot(rows, at):
    """Select the latest published revision first. Never revive its predecessor."""
    revisions=defaultdict(list)
    for r in rows:
        if r['modified'] <= at:
            revisions[str(r['id'])].append(r)
    visible=[]
    for group in revisions.values():
        latest=max(r['modified'] for r in group)
        for row in group:
            if row['modified']!=latest:
                continue
            r=dict(row)
            # Archive extracts can carry a closure time only known later.
            if r.get('closed') is not None and r['closed']>at:
                r['closed']=None
            state='active'
            if r.get('closed') is not None:
                state='withdrawn'
            else:
                start=r.get('impact_start',r.get('start'))
                end=r.get('impact_end',r.get('end'))
                if start is None or (end is not None and end<=start): state='unknown'
                elif at<start: state='scheduled'
                elif end is None: state='open'
                elif at>=end: state='elapsed'
            r['state']=state
            visible.append(r)
    return sorted(visible,key=lambda r:(r['modified'],str(r['id']),r['lift']))

def has_cycle(pairs):
    """Topological elimination also detects loops with more than two lifts."""
    incoming=defaultdict(int)
    outgoing=defaultdict(list)
    for source,target in set(pairs):
        outgoing[source].append(target)
        incoming.setdefault(source,0)
        incoming[target]+=1
    ready=[node for node,count in incoming.items() if not count]
    while ready:
        for node in outgoing[ready.pop()]:
            incoming[node]-=1
            if not incoming[node]: ready.append(node)
    return any(incoming.values())

def instructions(row, use_headers=True):
    """Keep offsets relative to their original field, even on an empty body."""
    text=row.get('text') or ''
    if text.strip() or not use_headers:
        yield from references(text)
        return
    title=row.get('header') or ''
    for ref in references(title):
        prefix=title[:ref['offset']]
        if re.search(r'\b(?:use|take|follow|via)\b[^.!?;]*$',prefix,re.I):
            yield dict(ref,field='header')

def inspect(rows, at, *, use_headers=True):
    visible=snapshot(rows,at)
    active=[r for r in visible if r['state']=='active']
    unresolved=[r for r in visible if r['state'] in ('open','unknown','elapsed')]
    refs,edges,pending=[],[],[]
    applicable=active+[r for r in unresolved if r['state']=='open']
    targets=defaultdict(list)
    for row in applicable:
        targets[row['lift']].append(row)
    for row in applicable:
        for ref in instructions(row,use_headers):
            if ref['to']==row['lift']: continue
            arc={**ref,'from':row['lift'],'source':row['id']}
            refs.append(arc)
            for other in targets[ref['to']]:
                if other['id']==row['id']: continue
                issue={**arc,'target':other['id']}
                if row['state']==other['state']=='active': edges.append(issue)
                else: pending.append(issue)
    pairs={(r['from'],r['to']) for r in edges}
    loop=has_cycle(pairs)
    # A proposed revision must be present in the current sources, never guessed.
    # Quote a shared affirmative statement only. A single mention or a warning
    # that there is no shuttle must never become replacement instructions.
    updates=[r for r in active if re.search(r'(?:^|[.!?]\s+)a shuttle(?: bus)? is available\b',
                                            r.get('text') or '',re.I)]
    change=None
    if edges: status='loop' if loop else 'conflict'
    elif unresolved or pending or not active: status='unknown'
    elif (len(updates)==len(active)==2 and len({r['id'] for r in updates})==2
          and len({r['lift'] for r in updates})==2 and len({r['text'] for r in updates})==1):
        status='updated'
        change=updates[0]['text'].strip()
    else: status='limited'
    alternatives=sorted({a['to'] for a in refs} - {row['lift'] for row in active})
    return dict(at=at, status=status, notices=visible, conflicts=edges, possible=pending,
                links=refs, revision=change, unverified=alternatives)

def places(text, station):
    return {k for k,terms in ALIASES.get(station,{}).items()
            if any(re.search(r'\b'+re.escape(word)+r'\b',text,re.I) for word in terms)}

def match(text, station, lifts):
    direct={ref['to'] for ref in references(text)} & set(lifts)
    aliases=places(text,station) & set(lifts)
    return ('number' if direct else 'place' if aliases else None, sorted(direct or aliases))

def annotate(result, station, lines, hits=()):
    """Rank possible affected notes. Search hits alone cannot block or release a draft."""
    lifts={n['lift'] for n in result['notices'] if n['state']!='scheduled'}
    current={n['lift'] for n in result['notices'] if n['state']=='active'}
    hits={hit['id']:{**hit,'position':i+1} for i,hit in enumerate(hits)}
    clipped=[]
    for row in lines:
        basis,ids=match(row['text'],station,lifts)
        found=hits.get(row['id'])
        if basis:
            imperative=re.search(r'\b(?:use|take|enter|exit|board|follow|via)\b',row['text'],re.I)
            warning=re.search(r'\b(?:avoid|do not|closed|unavailable|never|instead of)\b',row['text'],re.I)
            access=re.search(r'\b(?:lifts?|elevators?|entrance|step[ -]free|accessible exit)\b',
                             row['text'],re.I)
            unclear=(not imperative or warning or len(ids)>1 or not current.intersection(ids)
                     or (basis=='place' and (not access or len(places(row['text'],station))!=1)))
            action='review' if unclear or result['status'] in ('unknown','updated') else 'hold'
        elif found and found['position']<=2: action='candidate'
        else: action='unchanged'
        clipped.append({**row,'action':action,'matched':ids,'basis':basis,'retrieval':found})
    return clipped

def query_for(check):
    return ' '.join(dict.fromkeys(r['header'] for r in check['notices'] if r['state']=='active'))[:750]
