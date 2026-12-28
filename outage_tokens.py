"""Lexical ID support for standalone classifiers, preserving verbatim offsets."""
import re

from language import RX


def expanded(base=RX):
    """Recognize longer asset families and quotes, without any role rules."""
    grammar = dict(base)
    code = r"[a-z]-?\d{1,5}|[a-z]"
    wider = r"[a-z]{2,5}-?\d{1,5}[a-z]?|" + code
    # Only open a quote before an identifier. A matching closing quote
    # may also separate the first mention from another item in the list.
    quote = r"""['"‘“]"""
    close = r"""['"’”]"""
    for name in ("mention", "next"):
        text = base[name].pattern
        if text.count(code) != 1 or text.count(r"#?\s*") != 1:
            raise ValueError("Check upstream ID capture groups")
        text = text.replace(code, wider).replace(r"#?\s*", r"#?\s*" + quote + "?")
        if name == "next":
            text = "^" + close + "?" + text[1:]
        else:
            text = text.replace(r"no\.?|number", r"nos?\.?|number")
            text = text.replace(r"(?=[a-z]-?\d|", r"(?=[a-z]{1,5}-?\d|")
        grammar[name] = re.compile(text, base[name].flags)
    return grammar


EXPANDED = expanded()
