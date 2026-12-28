"""English equipment identifiers and cues, shared with the portable browser."""
import json
from pathlib import Path
import re

RULES=json.loads((Path(__file__).parent/'data/language.json').read_text(encoding='utf-8'))
RX={k:re.compile(v,re.I) for k,v in RULES.items()}

def canonical(raw,source=''):
    name=re.sub(r'[\s-]','',raw).upper()
    if name[-1:].isalpha() and name[:1].isdigit():
        # A local suffix belongs to the agency's EL family only when the
        # source equipment itself establishes this convention.
        if not source.upper().startswith('EL'):
            return ''
        return 'EL'+name
    return name

def candidates(text,source=''):
    end=0
    for m in RX['mention'].finditer(text):
        if m.start()<end: continue
        token=m[1] or m[2]
        group=[(token,m.end()-len(token))]
        end=m.end()
        while tail:=RX['next'].match(text[end:]):
            if RX['address'].match(text[end+tail.end():]): break
            end+=tail.end()
            group.append((tail[1],end-len(tail[1])))
        yield m.start(),end,group

def references(text,source='',literal=False):
    """Emit the original coordinate range even for normalized equipment IDs."""
    text=text or ''
    for start,end,group in candidates(text,source):
        left=text[:start]
        clause=RX['boundary'].split(left)[-1]
        suffix=text[end:]
        sentence=re.split(r'[.!?;\n]',left)[-1]+text[start:end]+re.split(r'[.!?;\n]',suffix)[0]
        if not literal and (
            RX['forbid'].search(clause) or RX['landmark'].search(clause)
            or RX['blocked'].search(suffix) or RX['future'].search(sentence)
            or (RX['description'].search(suffix) and not RX['imperative'].search(clause))
        ):
            continue
        use='access'
        for part in RX['heading'].finditer(left):
            use=part[1].lower()
        for raw,offset in group:
            code=canonical(raw,source)
            if code:
                yield {'to':code,'use':use,'offset':offset,'length':len(raw)}
