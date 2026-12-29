"""Separate use cases in a passenger notice and compare explicit, ordered directions."""
import re
import unicodedata

import access_reader as base
import lift_steps
import location_reader

load=base.load
parse_ids=base.parse_ids
contextualize=base.contextualize
compare_exits=base.compare_exits

# A freight elevator can also be the passenger detour. Require an instruction
# about what is transported, anchored to the specific mention and its clause.
OBJECT=r"(?:goods|freight|cargo|deliveries|parcels)"
PURPOSE=(r"(?:for\s+(?:temporary\s+)?(?:(?:carrying|moving|transporting)\s+)?"
         +OBJECT+r"(?:\s+(?:transportation|transport|delivery|deliveries))?"
         r"|to\s+(?:carry|move|transport)\s+"+OBJECT+r")(?:\s+only)?")
BEFORE=re.compile(r"(?:^|[;,.:!?\n])\s*(?:[^\w\s]{1,6}\s+)?(?:"+PURPOSE+r"|deliveries\s+only)\s*[,:\-–—]?\s*(?:please\s+)?$",re.I)
AFTER=re.compile(r"^[ \t]*"+PURPOSE+r"[ \t]*(?=$|[,.;:!?\n])",re.I)
ACTION=re.compile(r"\b(?:use|take)\s+(?:the\s+)?(?:elevator|lift)s?\s*(?:(?:no\.?|number)\s*)?#?\s*$",re.I)
NEGATE=re.compile(r"\b(?:never|not|avoid|cannot|don't|don’t)\b",re.I)


def goods_instruction(text,mention):
    _,a,_=mention.codes[0]
    b=mention.codes[-1][2]
    left=text[max(0,a-165):a]
    action=ACTION.search(left)
    if not action:
        return False
    prefix=left[:action.start()]
    if NEGATE.search(re.split(r"[.;!?\n]",prefix)[-1]):
        return False
    return bool(BEFORE.search(prefix) or AFTER.match(text[b:b+140]))


def nearby_exits(text,source):
    """Keep exits beside recommended, numbered lifts even without a location fallback."""
    seen={tuple(p["span"]) for p in source["places"]}
    for key in source["model"]:
        a,b=source["evidence"][key]
        left=re.split(r"[.;!?\n]",text[max(0,a-160):a])[-1]
        right=re.split(r"[.;!?\n]",text[b:b+160],maxsplit=1)[0]
        if not ACTION.search(left) or location_reader.EN_VETO.search(left+right):
            continue
        # A nearby exit is a place only. Ignore ranges, mixed actions, and
        # partial matches such as 'exit 3-4' or 'exit 2 in an emergency'.
        if not re.fullmatch(r"\s+(?:at|near|beside|next to)\s+exits?\s+\d{1,3}[a-z]?"
                            r"(?:\s*(?:/|,|and|or)\s*\d{1,3}[a-z]?){0,6}\s*",right,re.I):
            continue
        for item in location_reader.places(text,[(b,b+len(right))]):
            span=tuple(item["span"])
            if span not in seen:
                seen.add(span)
                yield item


def predict(text,weights):
    goods=[]
    def is_goods(source,mention):
        if not goods_instruction(source,mention):
            return False
        goods.extend(dict(id=key,span=[a,b]) for key,a,b in mention.codes)
        return True

    result=base.predict(text,weights,additional_filter=is_goods)
    offsets={tuple(m["span"]) for m in goods}
    if offsets:
        # Removing a numeric candidate can cause the fallback reader to mark
        # its entire clause as an unnamed passenger lift. Suppress that overlap.
        kept=[(a,b) for a,b in result["description_spans"]
              if not any(a<v and b>u for u,v in offsets)]
        result["description_spans"]=[list(pair) for pair in kept]
        result["places"]=[p for p in result["places"]
                          if any(a<=p["span"][0] and p["span"][1]<=b for a,b in kept)]
    for item in result["excluded"]:
        if tuple(item["span"]) in offsets:
            item["reason"]="goods"
    result["goods"]=goods
    result["places"]=sorted([*result["places"],*nearby_exits(text,result)],key=lambda p:p["span"])
    result["steps"]=lift_steps.extract(text)
    return result


def compare(source,draft):
    out=base.compare(source,draft)
    copied=sorted({m["id"] for m in source.get("goods",[])} & set(draft))
    out["goods"]=copied
    if copied:
        out["hold"]=True
        if out["status"]=="manual":
            out["status"]="check"
    return out


def _index(paths):
    indexed={}
    for path in paths:
        direction=" ".join(unicodedata.normalize("NFKC",path["direction"]).casefold().split())
        if not direction or direction in indexed:
            return None
        indexed[direction]=path
    return indexed


def compare_directions(source,draft):
    """Align named directions, never the positions of two sentences or a set of IDs."""
    if not source["paths"]:
        return None
    result=dict(status="manual",rows=[],hold=True,
                conditions=bool(source["condition_spans"]),draft_conditions=bool(draft["condition_spans"]))
    result["same_ids"]=set(source["model"])==set(draft["model"])
    result["unconfirmed_assistance"]=sorted(set(source["assisted"])-set(draft["assisted"]))
    a,b=_index(source["paths"]),_index(draft["paths"])
    if not a or not b:
        result["reason"]="missing" if b=={} else "ambiguous"
        return result
    for key in dict.fromkeys([*a,*b]):
        left=a[key]["ids"] if key in a else []
        right=b[key]["ids"] if key in b else []
        result["rows"].append(dict(direction=(a.get(key) or b[key])["direction"],
                                   source=left,draft=right,same=left==right))
    if a.keys()!=b.keys():
        result["reason"]="unmatched"
    else:
        result["status"]="same" if all(row["same"] for row in result["rows"]) else "different"
    return result
