"""Surface staff instructions and keep equipment comparison separate from movement review."""
from dataclasses import replace
import re

import instruction_review
import prose_review as base

load=base.load
parse_ids=base.parse_ids
compare_exits=base.compare_exits
compare_directions=base.compare_directions
compare=base.compare

# The existing model reads (A15 or 02). Present a numeric-first pair in that
# order only for a clear passenger instruction. Do not generate any new code.
PAIR=re.compile(r"\b(?:lift|elevator)s?[ \t]*\([ \t]*(\d{1,5})([ \t]+or[ \t]+)"
                r"([A-Z]{1,4}\d{1,5})(?=[ \t]*(?:\)|(?:ï¿½[ \t]*)?exit[ \t]+\w+\)))",re.I)
USE=re.compile(r"\b(?:take|use|ride|(?:travel|proceed|walk)\b[^.!?;\n]{0,80}\bto)\s+"
               r"(?:the\s+)?(?:(?:parking|garage|passenger)\s+){0,2}$",re.I)
VETO=re.compile(r"\b(?:not|no|never|avoid|don['’]t|cannot|mustn['’]t|unless|if|until|after|when|"
                r"closed|unavailable|out of service|freight|goods|only|deliveries|staff|instead of|"
                r"minutes|floors|people|passengers|kilograms|kg|respectively|former|latter)\b",re.I)
STAIR=re.compile(r"階段昇降機|チェアメイト")
STAFF=re.compile(r"駅?係員|誘導員|駅員|操作員")
LIMIT=re.compile(r"重量|利用制限|耐荷重|幅[：: ]?[０-９0-9]")


def prepared(text):
    """The length stays constant. Record the two original offsets for every swap."""
    spans={}
    def adapt(m):
        start=max(text.rfind(c,0,m.start()) for c in "\n.!?;")+1
        tail=re.split(r"[.!?;\n]",text[m.end():m.end()+200],maxsplit=1)[0]
        after=tail.partition(")")[2].strip()
        if (not USE.search(text[start:m.start()]) or VETO.search(text[start:m.start()]+" "+tail)
                or (after and not re.match(r"(?:up|down|to|at|near|toward|by)\b",after,re.I))):
            return m[0]
        a,b=m.start(1),m.end(3)
        spans[a,a+len(m[3])]=m.span(3)
        spans[b-len(m[1]),b]=m.span(1)
        return text[m.start():a]+m[3]+m[2]+m[1]
    return PAIR.sub(adapt,text),spans


def contextualize(text):
    value,spans=prepared(text)
    for m in base.contextualize(value):
        if not spans:
            yield m
            continue
        codes=((key,*spans.get((a,b),(a,b))) for key,a,b in m.codes)
        yield replace(m,codes=tuple(sorted(codes,key=lambda x:x[1])))


def restore(data,spans):
    """Project evidence including conflicts back to exact spans in the original prose."""
    def original(span):
        return list(spans.get(tuple(span),span))
    data["evidence"]={k:original(v) for k,v in data["evidence"].items()}
    for name in ("warnings","affected","excluded","goods","maintenance","instruction_mentions",
                 "map_leads","track_leads"):
        for record in data[name]:
            if "span" in record:
                record["span"]=original(record["span"])
    for record in data["conflicts"]:
        record["recommendation_span"]=original(record["recommendation_span"])
        record["affected_spans"]=[original(s) for s in record["affected_spans"]]


def support(text):
    """Show the source, without making a claim that the device is available."""
    lifts=list(STAIR.finditer(text))
    result={}
    if not lifts:
        return result
    for line in re.finditer(r"[^。\n！？]+[。！？]?",text):
        if not any(line.start()-240<=m.start()<=line.end()+240 for m in lifts):
            continue
        for key,pattern in (("stairlift",STAIR),("staff",STAFF),("limit",LIMIT)):
            if pattern.search(line[0]):
                result.setdefault(key,[]).append(list(line.span()))
    return result


def predict(text,weights):
    if not isinstance(text,str) or not text.strip() or len(text)>16000:
        raise ValueError("Provide one nonempty notice up to 16,000 characters.")
    value,spans=prepared(text)
    result=base.predict(value,weights)
    if spans:
        restore(result,spans)
    result["support"]=support(text)
    evidence={tuple(s) for group in result["support"].values() for s in group}
    if evidence:
        evidence.update(tuple(s) for s in result["condition_spans"])
        result["condition_spans"]=[list(s) for s in sorted(evidence)]
    return result


def compare_draft(text,draft,source,target):
    # A separate movement check stays on the screen. A manual movement
    # referral must not suppress a concrete equipment discrepancy.
    manual=any(r["steps"] and r["steps"]["manual"] for r in (source,target))
    if manual:
        source=dict(source,steps=None)
        target=dict(target,steps=None)
    outcome=instruction_review.compare(text,draft,source,target,contextualize=contextualize)
    outcome["movement_review"]=manual
    return outcome
