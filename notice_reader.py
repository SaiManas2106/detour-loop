"""A narrow warning check for the standalone reader. Preserve every source span."""
import re
import map_reader as base

load = base.load
contextualize = base.contextualize
THRESHOLD = base.THRESHOLD

# Only direct prohibitions that end exactly at the start of a mention.
# A later independent instruction, even for the same ID, gets a fresh vote.
PROHIBITION = re.compile(
    r"\b(?:(?:(?:do\s+not|don['’]t|never)\s+(?:use|take|board|ride)|avoid(?:\s+using)?)"
    r"\s+(?:the\s+)?(?:elevator|lift)s?(?:\s+(?:no\.?|number))?"
    r"|(?:n['’](?:utilisez|empruntez)|ne\s+prenez)\s+pas\s+(?:l['’]|les\s+)ascenseurs?"
    r"|(?:nutzen|benutzen|nehmen)\s+sie\s+nicht\s+(?:den\s+aufzug|die\s+aufzüge))"
    r"[ \t#№:.-]*\Z", re.I)


def predict(text, weights):
    warnings = []

    def eligible(source):
        for m in contextualize(source):
            start = m.codes[0][1]
            prefix = source[max(0, start - 120):start]
            if PROHIBITION.search(prefix):
                warnings.extend(dict(id=key, span=[a, b]) for key, a, b in m.codes)
            else:
                yield m

    result = base.previous.classify(text, weights, eligible, base.features)
    result["warnings"] = warnings
    return result
