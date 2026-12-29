"""Compare explicit vertical movements in one English journey without assigning lift IDs."""
from itertools import zip_longest
import re

LIFT = r"(?:lift|elevator)s?"
ACTION = re.compile(r"\b(?:take|use|ride)\s+(?:(?:the|a|an|another|next|other|passenger)\s+){0,3}"
                    + LIFT + r"(?:[ \t]+(?:at|by|beside|near|next to|opposite|inside|outside)"
                    r"[ \t]+(?P<place>[^.;!?\n:]{1,96}?))?\s+(?P<move>up|down)\b"
                    r"(?!\s+to\s+\d+\s+(?:people|passengers|persons|kg|lb)\b)", re.I)
# Only an explicit neighboring-lift direction standing on its own qualifies
# as context. It is not a second vertical step or a verified working lift.
CONTEXT = re.compile(r"(?:^|[.!?;\n])\s*(?:\d+[.)]\s*)?(?:please\s+)?(?:use|take)\s+"
                     r"(?:the\s+)?(?:adjacent|nearby|neighboring|neighbouring|other)\s+"
                     r"(?:(?:in[- ]service|available|working)\s+)?"+LIFT+r"(?=\s*(?:[.!?;\n]|$))",re.I)
INTERVENING = re.compile(r"\b(?:go|walk|step|head|then|take|ride|turn|climb|stairs?|ramp|escalators?|"
                         r"before|after|leading|going|and|out|up|down)\b",re.I)
UNCERTAIN = re.compile(
    r"\b(?:not|never|avoid|cannot|don['’]t|can't|no|instead|except|unless|either|or|otherwise|"
    r"alternatively|if|unavailable|closed|broken|out of (?:order|service)|mustn['’]t)\b",re.I)
PLATFORM = re.compile(r"\bplatforms?\s+(\d{1,3}[a-z]?(?:\s*/\s*\d{1,3}[a-z]?)*)(?![\w/-])", re.I)
OTHER_LIFT = re.compile(r"\b" + LIFT + r"\b", re.I)


def extract(text):
    """Keep offsets in the exact source. Do not turn a warning into a positive step."""
    hits = list(ACTION.finditer(text))
    if not hits:
        return None
    context=list(CONTEXT.finditer(text))
    blocked = (bool(UNCERTAIN.search(text)) or len(hits)+len(context)!=len(OTHER_LIFT.findall(text))
               or any(INTERVENING.search(m["place"] or "") for m in hits))
    return dict(manual=blocked,
                moves=[] if blocked else [dict(move=m["move"].lower(),span=list(m.span("move"))) for m in hits],
                platforms=[re.sub(r"\s+", "", m[1]).upper() for m in PLATFORM.finditer(text)])


def compare(source,draft):
    """Flag the first observable difference. This cannot tell which sentence was edited."""
    if source is None:
        return None
    result = dict(hold=True,status="manual",first=None,source=[],draft=[],
                  source_platforms=source["platforms"],draft_platforms=draft["platforms"] if draft else [])
    if not draft or source["manual"] or draft["manual"]:
        return result
    for side, data in (("source",source), ("draft",draft)):
        result[side]=[m["move"] for m in data["moves"]]
    result["first"]=next((i for i,(a,b) in enumerate(zip_longest(result["source"],result["draft"]),1)
                          if a!=b),None)
    result["status"]=("different" if result["first"] else
                      "platforms" if result["source_platforms"]!=result["draft_platforms"] else "same")
    return result
