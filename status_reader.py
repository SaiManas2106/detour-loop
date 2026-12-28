"""Local copy review with source offsets for explicit outage clauses."""
import re
import copy_reader as base

load = base.load
parse_ids = base.parse_ids
compare_exits = base.compare_exits

# A UTF-8 no-break space decoded as Latin-1 takes two code points. Preserve
# both positions in the analysis view. Never rewrite the editor's source.
BAD_SPACE = re.compile("\u00c2\u00a0")
LIFT = re.compile(r"\b(?:lift|elevator)\s*(?:(?:no\.?|number)\s*)?#?\s*$",re.I)
LOCATION = re.compile(r"^[ \t]*(?:\((?:[^()\n;!?]|\([^()\n]{1,60}\)){1,160}\)|"
                      r",[ \t]*(?:from|between|at|near|serving|connecting|on)\b[^,\n;!?]{1,150},)",re.I)
DOWN = re.compile(r"^[ \t]*(?:(?:is|remains|will be)[ \t]+)?(?:(?:temporarily|currently|still)[ \t]+)?"
                  r"(?:unavailable|out of (?:service|order)|closed|not in service)\b",re.I)
OTHER = re.compile(r"\b(?:lift|elevator|use|take|unless|if|when|while)\b",re.I)
CONDITIONAL = re.compile(r"\b(?:if|unless|whether|when|once|in case|should|until)\b",re.I)
ABBR = re.compile(r"\b(?:st|rd|ave|blvd|dr|sq|ln|pl|ct|mt|ft)\.",re.I)


def view(text):
    return BAD_SPACE.sub("  ", text)


def contextualize(text):
    return base.contextualize(view(text))


def reported(text,mention):
    """Only attach a status to its own singular subject, never to the next clause."""
    if len(mention.codes)!=1:
        return False
    _,a,b = mention.codes[0]
    prefix = text[max(0,a-180):a]
    label = LIFT.search(prefix)
    if not label:
        return False
    left = re.split(r"[\n.;!?]",prefix[:label.start()])[-1]
    if CONDITIONAL.search(left):
        return False
    right = text[b:b+245]
    location = LOCATION.match(right)
    if location:
        if OTHER.search(location[0]) or "." in ABBR.sub("",location[0]):
            return False
        right = right[location.end():]
    return bool(DOWN.match(right))


def predict(text,weights,*,additional_filter=None):
    if not isinstance(text,str) or not text.strip() or len(text)>16000:
        raise ValueError("Provide one nonempty notice up to 16,000 characters.")
    affected = []
    def status(source,m):
        if not reported(source,m):
            return bool(additional_filter and additional_filter(source,m))
        key,a,b = m.codes[0]
        affected.append(dict(id=key,span=[a,b]))
        return True

    data = base.predict(view(text),weights,status_check=status)
    data["affected"] = affected
    data["spacing_repaired"] = [list(m.span()) for m in BAD_SPACE.finditer(text)]
    conflicts = {c["id"]:c for c in data["conflicts"]}
    for item in affected:
        key = item["id"]
        if key in data["model"]:
            row = conflicts.setdefault(key,dict(id=key,affected_spans=[],
                                                recommendation_span=data["evidence"][key]))
            if item["span"] not in row["affected_spans"]:
                row["affected_spans"].append(item["span"])
    data["conflicts"] = list(conflicts.values())
    return data


def compare(source,draft):
    """Flag copying a reported outage even when there is no replacement ID."""
    result = base.compare_ids(source["model"],draft)
    blocked = sorted({item["id"] for item in source["affected"]} & set(draft))
    result["affected"] = blocked
    result["hold"] = bool(blocked or source["conflicts"] or source["update_spans"])
    if blocked and result["status"]=="manual":
        result["status"]="check"
        # Only the explicitly affected IDs have been verified in this branch.
        result["extra"]=blocked
    return result
