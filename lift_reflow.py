"""Recover probable soft wraps in English copy, one character for each source character."""
import re

EQUIPMENT = re.compile(r"\b(?:lifts?|elevators?|elevs?)\b", re.I)
ROW = re.compile(r"^(?:[*•→◦▪\-–—]|(?:[a-z]|[0-9]{1,3})[.)]\s)|[|\t]", re.I)
BOUNDARY = re.compile(
    r"^(?:staff|personnel|workers?|guests?|customers?|passengers?|visitors?|public|residents?|crew|"
    r"delivery|deliveries|goods|freight|security|contractors?|employees?|maintenance|emergency|"
    r"warning|notice|update|attention|directions?|access|from|effective|closed|out of service|"
    r"status|date|line|wing|building|tower|phase|zone|level|platform|option|step)\b", re.I)
RESTART = re.compile(r"^(?:Please|Do not|To (?:exit|board|enter|reach)|Use|Take|If|For|Instead|Otherwise|"
                     r"Alternatively|This|The|There|A|An|Passengers|Riders|Customers|Never|Avoid|When)\b")
ENDING = re.compile(r"[.?!:;。！？：；]$|\b(?:only|restricted|closed|out of service|maintenance|unavailable)$", re.I)
CONTINUE = re.compile(
    r"^(?:unavailable|closed|is|are|has|have|was|were|will|would|shall|remains?|out of|in service|"
    r"be|and|or|but|to|with|for|at|by|on|from|of|the|next|located|near|between|instead)\b")
TRAILING = re.compile(
    r"(?:,|\b(?:a|an|the|and|or|to|for|on|of|in|by|at|from|near|via|then|between|with|is|are|was|were|"
    r"will|be|not|out|please|use|take|ride|board|exit|enter|elevators?|lifts?|adjacent|nearby))$", re.I)
ASSET = re.compile(r"^(?:[Ee]levators?|[Ll]ifts?)\s+#?[A-Z]?\d")
INITIAL_CUE = re.compile(r"\b(?:use|take|ride|elevators?|lifts?)\b[^.?!;]{0,64}$", re.I)
INSIDE = re.compile(r"\b(?:use|take|ride|using|utili[sz]e|utili[sz]ing|via|reach|proceed to|transfer to|elevators?|lifts?)\b[^.?!;]{0,64}$", re.I)


def joins(left, right, depth, *, first=False):
    """Require a structural continuation. Width alone never licenses a merge."""
    if not first and re.match(r"^[^.:?!\d]{1,36}:\s", right):
        return False
    numeric = not first and re.search(r"\b(?:elevators?|lifts?)$", left, re.I) and re.match(r"^\d{2,5}\.(?:\s|$)", right)
    if (len(left) < 24 or not right or ROW.search(left) or (ROW.search(right) and not numeric)
            or ENDING.search(left) or RESTART.match(right) or (left.isupper() and ":" in left)):
        return False
    if re.search(r"\b(?:deliveries|staff|employees?|crew|freight|goods|contractors?)\b", left, re.I):
        return False
    if ASSET.match(left) and ASSET.match(right):
        return False
    if depth > 0 and not re.search(r"\b(?:staff|employees?|crew|freight|goods|deliveries|only)\b", right, re.I):
        return True
    if BOUNDARY.match(left) and re.search(r"\b(?:only|access|restricted|instructions|notice|route)\b", left, re.I):
        return False
    if BOUNDARY.match(right) and not CONTINUE.match(right):
        return False
    if CONTINUE.match(right) or re.match(r"^(?:St|Rd|Ave|Dr|Blvd)\.\s", right) or TRAILING.search(left) or right.startswith("("):
        return True
    cue = INITIAL_CUE if first else INSIDE
    if ASSET.match(right):
        return bool(cue.search(left) and not re.search(r"\b(?:outage|unavailable|closed|replacement)\b", left, re.I))
    return right[0].islower() or bool(cue.search(left) and right[:1].isupper() and " " in right)


def unwrap(text, *, first=False):
    if "\n" not in text or not EQUIPMENT.search(text):
        return text
    parts = re.split(r"(\r?\n)", text)
    width = max(len(p.rstrip()) for p in parts[::2])
    # A likely greedy-wrap boundary requires that adding one more word
    # would exceed even the longest observed line. Never force a width.
    if width > 132:
        return text
    depth = 0
    for i in range(1, len(parts), 2):
        left, right = parts[i-1].strip(), parts[i+1].strip()
        depth = max(0, depth + left.count("(") - left.count(")"))
        if right and len(left) + 1 + len(right.split(maxsplit=1)[0]) > width and joins(left, right, depth, first=first):
            parts[i] = " "*len(parts[i])
        else:
            depth = 0
    return "".join(parts)
