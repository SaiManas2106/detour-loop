"""Numeric baseline from a0eaed4. Frozen for the language study."""
import re

REF = re.compile(r'\b(?:elevator|lift|elv|elev)s?\.?\s*#?\s*(\d{2,5}\b(?:\s*(?:,|/|&|\band\b|\bor\b)\s*(?:and\s+|or\s+)?#?\d{2,5}\b)*)',re.I)
HEADING = re.compile(r'\bto\s+(exit|board|enter|transfer)(?:\s+(?:the\s+)?[\w-]+(?:\s+[\w-]+){0,3}\s+line)?\s*[:,]',re.I)
NEGATE = re.compile(r"\b(?:do\s+not|don['’]t|cannot|can['’]t|must\s+not|avoid|never|unable\s+to|instead\s+of|rather\s+than|except)\b",re.I)
BOUNDARY = re.compile(r'[.!?;]|(?:,|[–—]|\band\b|\bbut\b)\s*(?=(?:instead\s+)?(?:use|take|board|exit|enter|go)\b)',re.I)
NEGATIVE = re.compile(r'^\s*(?:(?:is|are|remains?|will\s+be|was|were|also|currently|temporarily|both|still)\s+)*(?:unavailable|out\s+of\s+service|closed|down|not\s+(?:working|available)|out\s+of\s+order)\b',re.I)
EXCLUDED = re.compile(r'\b(?:instead of|rather than|not|except)\s+(?:the\s+)?$',re.I)

def references(text):
    """Yield directed references and their exact evidence spans, preserving alternatives."""
    text = text or ''
    for m in REF.finditer(text):
        left=text[:m.start()]
        # A new imperative can reverse an earlier prohibition within one sentence.
        clause=BOUNDARY.split(left)[-1]
        if NEGATE.search(clause) or EXCLUDED.search(clause) or NEGATIVE.search(text[m.end():]):
            continue
        purpose='access'
        for part in HEADING.finditer(left):
            purpose=part[1].lower()
        for number in re.finditer(r'\d{2,5}',m[1]):
            offset=m.start(1)+number.start()
            yield {'to':number[0], 'use':purpose,'offset':offset,'length':len(number[0])}
