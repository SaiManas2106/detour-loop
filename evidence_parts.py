"""Supplementary checks for explicit compound questions. Always retain the original question."""
import re

JOIN = re.compile(r"(?:,\s*|\s+)and\s+(?=(?:exactly\s+)?(?:who|what|when|where|why|which|how)\b)", re.I)


def parts(question):
    """Use two verbatim fragments only for one unambiguous split point. No context rewriting."""
    pair = JOIN.split(question)
    if len(pair) != 2 or any(len(re.findall(r"\w+", s)) < 3 for s in pair):
        return ()
    return tuple(s.strip() for s in pair)
