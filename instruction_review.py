"""Check where a lift occurs in two instructions. No routing or publication decisions."""
from collections import Counter
from dataclasses import dataclass
import re
import unicodedata

import prose_review

# Only independent, explicitly introduced instructions may move as blocks.
INTRO=re.compile(r"(?<![^.!?\n])[\t \r\n]*((?:if\s+(?:entering|exiting|boarding|leaving|transferring)"
                 r"|to\s+(?:enter|exit|board|access|reach|leave|transfer))\b[^,;:!?.\n]{0,120},)",re.I)
NOUN=re.compile(r"\belevator(s?)\b",re.I)
EITHER=re.compile(r"\s+or\s+(?:(?:the\s+)?(?:lift|elevator)\s+)?",re.I)
ORDER=re.compile(r"\b(?:former|latter|respectively|first of|second of)\b",re.I)


def words(s):
    s=" ".join(unicodedata.normalize("NFKC",s).casefold().split())
    return re.sub(r"\bunavailable\b","out of service",NOUN.sub(r"lift\1",s))


@dataclass(frozen=True)
class Part:
    span:tuple
    label:tuple
    shape:tuple
    slots:tuple
    positions:tuple
    ambiguous:bool

    def content(self):
        return self.shape,self.slots


def extract(text,reading,contextualize=prose_review.contextualize):
    """Retain exact source spans. A platform number alone is never a lift reference."""
    wanted=set(reading["model"])
    mentions=sorted({(a,b,key) for m in contextualize(text)
                     for key,a,b in m.codes if key in wanted})
    if {key for _,_,key in mentions}!=wanted or any(
            x[1]>y[0] for x,y in zip(mentions,mentions[1:])):
        return None
    headers=[(0,0)]+[m.span(1) for m in INTRO.finditer(text)]
    result={}
    for i,(start,body) in enumerate(headers):
        end=headers[i+1][0] if i+1<len(headers) else len(text)
        label=words(text[start:body])
        if label in result:
            return None
        shape,slots,positions=[],[],[]
        pos=body
        ambiguous=False
        for a,b,key in mentions:
            if b<=start or a>=end:
                continue
            if a<pos or b>end:
                return None
            gap=text[pos:a]
            if slots and EITHER.fullmatch(gap) and not ORDER.search(text[body:end]):
                slots[-1]=tuple(sorted((*slots[-1],key)))
                positions[-1]=(positions[-1][0],b)
            else:
                if slots and words(gap) in ("&","and","/","or",","):
                    ambiguous=True
                shape.append(words(gap))
                slots.append((key,))
                positions.append((a,b))
            pos=b
        shape.append(words(text[pos:end]))
        result[label]=Part((start,end),(start,body),tuple(shape),tuple(slots),tuple(positions),ambiguous)
    return result


def compare(text,draft,source,target,*,contextualize=prose_review.contextualize):
    """The ID check has priority. Compare assignments only after both sets match."""
    result=prose_review.compare_prose(source,target)
    if result["status"]!="same" or len(result["source"])<2:
        return result

    def report(kind,part=None,other=None,index=None):
        info=dict(kind=kind)
        if part is not None:
            info.update(notice=list(part.span),draft=list(other.span),label=list(part.label))
        if index is not None:
            info.update(left=list(part.positions[index]),right=list(other.positions[index]))
        result.update(status={"uncertain":"manual","aligned":"same"}.get(kind,"changed"),
                      assignment=info)
        return result

    left,right=extract(text,source,contextualize),extract(draft,target,contextualize)
    if not left or not right or left.keys()!=right.keys():
        return report("uncertain")
    differences=[k for k in left if left[k].content()!=right[k].content()]
    if not differences:
        return report("aligned")
    # Moving an entire labeled instruction preserves the association. Moving the
    # wording alone between those same labels changes who should follow it.
    if ("" not in differences and
            Counter(p.content() for p in left.values())==Counter(p.content() for p in right.values())):
        k=differences[0]
        a,b=left[k],right[k]
        index=next((i for i,(x,y) in enumerate(zip(a.slots,b.slots)) if x!=y),None)
        return report("direction",a,b,index)
    for key in differences:
        a,b=left[key],right[key]
        if a.shape!=b.shape or a.ambiguous or b.ambiguous:
            continue
        for i,(x,y) in enumerate(zip(a.slots,b.slots,strict=True)):
            if x!=y:
                return report("position",a,b,i)
    # A matching set cannot resolve a freely rewritten paragraph.
    return report("uncertain")
