"""Resolve short equipment instructions. Keep track-based leads out of direct IDs."""
import re

import location_reader as previous
from outage_mentions import Mention

load = previous.load
THRESHOLD = previous.THRESHOLD
compare_exits = previous.compare_exits

# A machine number alone is ambiguous. Require a recent identified lift and
# an instruction immediately attached to the *unit*, not to a later landmark.
CODE = r"(?:[A-Z]{1,4}-?)?\d{1,5}[A-Z]?"
UNIT = re.compile(r"(?<![a-zA-Z0-9-])("+CODE+r"(?:[ \t]*号機[ \t]*(?:と|または|又は|もしくは|及び|、)[ \t]*"+CODE+r"){0,8})[ \t]*号機")
UNIT_CODE = re.compile(CODE)
RESUME = re.compile(r"^[ \t]*号機[）)]?[ \t]*を?[ \t]*(?:ご利用|お使い|使用)(?:を?して)?(?:ください|下さい|願います)")
LANDMARK = re.compile(r"^\s*(?:号機)?[）)]?\s*(?:の)?(?:裏側|背後|反対側|向かい側?|向い|隣|横|奥|手前|右側|左側)"
                      r"(?:にある|の|に設置された)\s*(?:別の)?エレベータ")
OTHER = re.compile(r"エレベータ[ー]?|エスカレータ[ー]?|空調機|発電機|航空機|飛行機|給湯器|機械式駐車場|昇降機|洗濯機|自動販売機")
TRACK = r"(?:spoor|perron|track|platform)s?\s+(\d{1,3}[a-z]?(?:\s*/\s*\d{1,3}[a-z]?)*)"
BIND = re.compile(r"\b(?:lift|elevator)\s+([A-Z]?\d{1,4}[A-Z]?)\s+(?:naar|to|for|at|bij)\s+"+TRACK+r"\b",re.I)
EXIT = re.compile(r"\b(?:komt aan op|stap uit op|arrive at|alight at|return to)\s+"+TRACK+
                  r"\b[^.;!?\n]{0,75}?\b(?:met de lift|use the (?:lift|elevator))\b",re.I)
NEGATE = re.compile(r"\b(?:niet|geen|nooit|buiten dienst|not|never|cannot|avoid|closed|unavailable|out of service|don't|don’t)\b",re.I)


def extract(text, value):
    used = set()
    for m in previous.unit_mentions(text, value):
        used.update(a for _,a,_ in m.codes)
        yield m
    for hit in UNIT.finditer(value):
        a,b = hit.span(1)
        if not RESUME.match(value[b:b+55]):
            continue
        prefix=value[max(0,a-180):a]
        assets=list(OTHER.finditer(prefix))
        if not assets or not previous.base.WORD.fullmatch(assets[-1][0]):
            continue
        left=re.split(r"[。；！？\n]",prefix)[-1]
        if re.search(r"(?:[A-Za-z0-9]|号機)\s*[、，,/・–−～〜~—-]\s*$",left):
            continue
        right=re.split(r"[。；！？\n]",value[b:b+120],maxsplit=1)[0]
        if (previous.base.STOP.search(left+right) or previous.VETO.search(right)
                or re.search(r"以外|を除|ではなく|代わりに|利用不可|を避け",right)):
            continue
        # A time preamble scopes the instruction. It does not mark its object
        # as broken. Keep vetoes above, then score the operative clause only.
        clause=re.split(r"(?:期間中|作業中|工事中|点検中)(?:には|に|は|も)?[、 \t]*",left)[-1]
        codes=tuple((m[0],m.start(),m.end()) for m in UNIT_CODE.finditer(value,a,b)
                    if m.start() not in used)
        if codes:
            yield Mention(codes,clause[-80:],right,"","","native")


def contextualize(text):
    return extract(text,previous.base.normalize(text))


def decide(text, mention, labels):
    role=previous.decide(text,mention,labels)
    if mention.style=="native":
        end=mention.codes[-1][2]
        tail=text[end:end+60]
        if LANDMARK.match(tail):
            return "landmark"
        if role=="status" and RESUME.match(tail) and not previous.VETO.search(tail.split("。")[0]):
            return ""
    return role


def track_leads(text):
    """Suggest a same-notice cross-reference, never add it to the recommended IDs."""
    def key(s):
        return re.sub(r"\s","",s).lower()
    leads=[]
    for move in EXIT.finditer(text):
        start=max(text.rfind(delim,0,move.start()) for delim in ".;\n!?")+1
        end=re.search(r"[.;!?\n]",text[move.end():])
        stop=move.end()+end.start() if end else len(text)
        if NEGATE.search(text[start:stop]):
            continue
        found = [m for m in BIND.finditer(text,0,move.start()) if key(m[2])==key(move[1])]
        if len({m[1] for m in found})!=1:
            continue
        m=found[-1]
        leads.append(dict(id=m[1], track=key(move[1]), span=list(m.span(1)),
                          assignment=list(m.span()), direction_span=[start,stop]))
    return leads


def predict(text, weights, *, role=decide):
    data = previous.base.predict(text, weights, decide=role, extract=extract)
    current = data["description_spans"]
    ids = {span[0] for span in data["evidence"].values()}
    data["description_spans"] = sorted(current+list(previous.additional(text,current,ids)))
    data["places"] = previous.places(text,data["description_spans"])
    data["track_leads"] = track_leads(text)
    return data
