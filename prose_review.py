"""Review two passages with the same reader. Never infer permission to publish."""
import re
import unicodedata
from itertools import chain

import passenger_review as base

load=base.load
parse_ids=base.parse_ids
compare_exits=base.compare_exits
compare_directions=base.compare_directions
compare=base.compare

# A Korean unit list can use a middle dot. The original model recognizes the
# katakana middle dot. Translate only inside such a list, one code point for one.
KOREAN_LIST=re.compile(r"(?<![\d~～.·・-])\d{1,5}(?:[ \t]*[·・、,][ \t]*\d{1,5}){1,12}[ \t]*호기")
DOWN=re.compile(r"(?:^|[。！？；\n])\s*(?:第\s*)?([A-Za-z]{0,3}\d{1,5}[A-Za-z]?)\s*"
                r"[号號]\s*(?:电梯|電梯|升降机|升降機)\s*(?:已|现已|現已)?"
                r"(?:暂停使用|暫停使用|停止使用|暂停服务|暫停服務)(?=[，。；！\n]|[ \t]*$)")
KOREAN_STOP=re.compile(r"(?:엘리베이터|승강기)\s*\(?(\d{1,5})호기\)?(?:가|이|는|은)?\s*"
                       r"(?:(?:고장|수리|점검)(?:으)?로(?:\s*인해)?\s*)?"
                       r"운행\s*중지\s*중(?=에\s*있습니다[.!]?(?:\s|$)|입니다[.!]?(?:\s|$)|[.!]|$)")
WORKS=re.compile(r"equipamentos\s+(?:intervencionados|em\s+(?:obras|manutenção))\s*:",re.I)
PHASE=re.compile(r"\d+\.?\s*[ªaºo]?\s*fase\s*:?",re.I)
UNIT=re.compile(r"elevador\s+(?:n[.º°o]*\s*)?(\d{1,5}[a-z]?)\s*[–—-]\s*\S",re.I)


def view(text):
    return KOREAN_LIST.sub(lambda m:m[0].replace("·","・"),text) if "·" in text and "호기" in text else text


def contextualize(text):
    return base.contextualize(view(text))


def program(text):
    """Only treat list entries under a works heading as units in the program."""
    active=False
    for hit in re.finditer(r"[^\r\n]+",text):
        line=hit[0].strip()
        if not line:
            continue
        if WORKS.fullmatch(line):
            active=True
        elif active and not PHASE.fullmatch(line):
            entry=UNIT.match(line)
            if not entry:
                active=False
                continue
            offset=hit.start()+len(hit[0])-len(hit[0].lstrip())
            yield dict(id=entry[1].upper(),span=[offset+entry.start(1),offset+entry.end(1)])


def predict(text,weights):
    if not isinstance(text,str) or not text.strip() or len(text)>16000:
        raise ValueError("Provide one nonempty notice up to 16,000 characters.")
    result=base.predict(view(text),weights)
    result["maintenance"].extend(program(text))
    for m in chain(DOWN.finditer(text),KOREAN_STOP.finditer(text)):
        code=unicodedata.normalize("NFKC",m[1]).upper()
        span=list(m.span(1))
        record_affected(result,code,span)
    return result


def record_affected(result,code,span):
    """Keep both roles visible if a notice recommends its own unavailable lift."""
    if not any(x["span"]==span for x in result["affected"]):
        result["affected"].append(dict(id=code,span=span))
    if code in result["model"]:
        row=next((x for x in result["conflicts"] if x["id"]==code),None)
        if row is None:
            row=dict(id=code,affected_spans=[],recommendation_span=result["evidence"][code])
            result["conflicts"].append(row)
        if span not in row["affected_spans"]:
            row["affected_spans"].append(span)


def compare_prose(source,draft):
    """Compare explicit claims. Missing evidence is never a match."""
    def ids(row,field):
        return {x["id"] for x in row[field]}
    a,b=set(source["model"]),set(draft["model"])
    closed=ids(source,"affected")
    draft_closed=ids(draft,"affected")
    blocked=sorted(closed & b)
    cautions=("warnings","maintenance","goods")
    contrary=sorted(set().union(*(ids(row,k) for k in cautions for row in (source,draft))) & b)
    changed_cautions=[k for k in cautions if ids(source,k)!=ids(draft,k)]
    disputed=sorted(ids(source,"conflicts") | ids(draft,"conflicts"))
    reversed_status=sorted(draft_closed & a)
    changed_outage=bool(closed and draft_closed and closed!=draft_closed)
    if blocked or contrary or reversed_status or disputed:
        status="hold"
    elif changed_outage or (a and b and a!=b):
        status="changed"
    elif (not a or not b or closed!=draft_closed or changed_cautions or
          any(row[k] for row in (source,draft) for k in ("update_spans","condition_spans","paths","steps"))):
        status="manual"
    else:
        status="same"
    return dict(status=status,source=sorted(a),draft=sorted(b),source_affected=sorted(closed),
                draft_affected=sorted(draft_closed),blocked=blocked,contrary=contrary,
                disputed=disputed,reversed_status=reversed_status,changed_outage=changed_outage,
                changed_cautions=changed_cautions,hold=True)
