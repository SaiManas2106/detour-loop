"""Conservative evidence filter, independent of station, labels and search provider."""
import re

# Common English filler and search verbs carry little evidence of a match.
FILLER=set("""a about after all along am an and any are as at be before between both by
can check could did do does for from get getting have how i in into is it its look me
mention my of on or our out please search show tell than that the their there these
this to up us via was we what when where which who with would you your find help
direction directions line wording information describe review advice explicitly""".split())

def words(text):
    return {w for w in re.findall(r"[a-z0-9]+",text.lower()) if w not in FILLER and len(w)>1}

def support(query,text):
    """Two distinct shared terms covering 30% of the question, or a matching ID.

    Unsupported numbers always block the suggestion. Shared words support
    retrieval only. They never establish that a factual answer is present.
    """
    asked=words(query)
    common=asked & words(text)
    numbers={w for w in asked if w.isdigit()}
    if not asked or numbers-common:
        return []
    if (numbers and len(asked)<=3) or (len(common)>=2 and len(common)/len(asked)>=0.30):
        return sorted(common)
    return []

def suggestions(query,docs,hits):
    return [{'id':r['id'],'evidence':anchors} for r in hits[:2]
            if (anchors:=support(query,docs[r['id']]['text']))]
