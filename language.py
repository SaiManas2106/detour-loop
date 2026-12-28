"""English equipment identifiers and cues, shared with the portable browser."""
import json
from pathlib import Path
import re

RULES=json.loads((Path(__file__).parent/'data/language.json').read_text(encoding='utf-8'))
RX={k:re.compile(v,re.I) for k,v in RULES.items()}

def canonical(raw,source='',rules=RX):
    # A hyphen between numeric segments is part of the asset name.
    if RX['segmented'].fullmatch(raw):
        return re.sub(r'\s','',raw)
    name=re.sub(r'[\s-]','',raw).upper()
    if name[-1:].isalpha() and name[:1].isdigit():
        # A local suffix belongs to the agency's EL family only when the
        # source equipment itself establishes this convention.
        if not source.upper().startswith('EL'):
            return name if 'localSuffix' in rules and rules['localSuffix'].fullmatch(name) else ''
        return 'EL'+name
    return name

def admissible(text,raw,start,rules):
    if 'segmented' not in rules:
        return True
    left,right=text[:start],text[start+len(raw):]
    if len(raw)==1 and raw.isalpha():
        # Lowercase articles in "take the lift a few stops" aren't labels.
        if not re.fullmatch('[A-Z]',raw):
            return (raw != 'a' and 'routeLetter' in rules and left.endswith('\n')
                    and bool(rules['routeLetter'].match(right)))
    if rules['segmented'].fullmatch(raw):
        if rules['pluralRange'].search(left) and not rules['listContinuation'].match(right):
            return False
        if rules['timeOrRange'].match(right):
            return False
    if raw.startswith('x') and left.rstrip().endswith('(') and right.lstrip().startswith(')'):
        if rules['countLabel'].fullmatch('('+raw+')'):
            return False
    return True


def candidates(text,source='',rules=RX):
    end=0
    for m in rules['mention'].finditer(text):
        if m.start()<end: continue
        # An omitted noun in a series needs an earlier, explicit lift
        # direction in the same sentence and a travel purpose after the ID.
        token=m[1] or m[2]
        if token is None:
            if not rules['series'].search(text[:m.start()]):
                continue
            token=m[3]
        if not admissible(text,token,m.end()-len(token),rules):
            continue
        group=[(token,m.end()-len(token))]
        end=m.end()
        while tail:=rules['next'].match(text[end:]):
            if rules['address'].match(text[end+tail.end():]): break
            if not admissible(text,tail[1],end+tail.end()-len(tail[1]),rules):
                break
            end+=tail.end()
            group.append((tail[1],end-len(tail[1])))
        yield m.start(),end,group

def references(text,source='',literal=False,rules=RX):
    """Emit the original coordinate range even for normalized equipment IDs."""
    text=text or ''
    for start,end,group in candidates(text,source,rules):
        left=text[:start]
        clause=rules['boundary'].split(left)[-1]
        suffix=text[end:]
        if 'statusSeparator' in rules:
            suffix=rules['statusSeparator'].sub(' ',suffix,count=1)
        # A parenthesized equipment list may be followed by an outage status.
        # Keep the original token offsets even when ignoring its closing bracket.
        if 'closeCode' in rules and '(' in text[start:end]:
            suffix=rules['closeCode'].sub(" ",suffix,count=1)
        sentence=re.split(r'[.!?;\n]',left)[-1]+text[start:end]+re.split(r'[.!?;\n]',suffix)[0]
        # A directly following retraction can invalidate the quoted instruction.
        # Do not let a retraction cross another instruction in the same sentence.
        if not literal and 'withdrawnAdvice' in rules:
            if rules['withdrawnAdvice'].match(rules['scope'].split(suffix)[0]):
                continue
        # A fresh imperative can supersede an earlier description, but a
        # conditional reopening must still scope over the entire direction.
        if not literal and 'pending' in rules:
            focus=clause+text[start:end]+rules['scope'].split(suffix)[0]
            if rules['pending'].search(focus):
                continue
            if not rules['onlyWhen'].search(sentence):
                sentence=focus
        # A mention is not a rider instruction without a direction or purpose.
        # Terse stand-alone lists remain supported for station signs.
        if not literal and 'intent' in rules:
            intended=rules['intent'].search(clause) or rules['purpose'].search(suffix)
            if not intended or (rules['passive'].search(suffix) and not rules['imperative'].search(clause)):
                continue
        # A bare station directory row has no instruction before the ID.
        # Preserve positive cues such as "Recommended lift" and "Take lift".
        if not literal and 'inventory' in rules and not clause.strip() and rules['inventory'].match(suffix):
            continue
        # A location phrase can separate equipment and its status. Stop at
        # another piece of equipment, a new direction or a condition.
        location=rules['location'].match(suffix) if 'location' in rules else None
        status=suffix[location.end():] if location else suffix
        motion=('motion' in rules and rules['motion'].search(clause)
                and rules['direction'].search(suffix))
        if not literal and (
            ('crew' in rules and (rules['crew'].search(clause) or rules['condition'].search(sentence)))
            or rules['forbid'].search(clause) or rules['landmark'].search(clause)
            or (not motion and (rules['blocked'].search(suffix) or rules['blocked'].search(status))) or rules['future'].search(sentence)
            or (rules['description'].search(suffix) and not rules['imperative'].search(clause))
        ):
            continue
        use='access'
        for part in rules['heading'].finditer(left):
            use=part[1].lower()
        for raw,offset in group:
            # Outside an established EL family a suffix can also denote a
            # route. A bare equipment list alone is too weak to link it.
            if (not literal and 'localSuffix' in rules and rules['localSuffix'].fullmatch(raw)
                    and not source.upper().startswith('EL')
                    and not (rules['imperative'].search(clause) or rules['purpose'].search(suffix))):
                continue
            code=canonical(raw,source,rules)
            if code:
                yield {'to':code,'use':use,'offset':offset,'length':len(raw)}
