"""An explicitly requested view of all texts. An ordering cannot establish sufficiency."""
from citation_watch import digest
from linked_review import score_one


def ordered(question, lines, raw, withdraw=None):
    if not lines or withdraw is not None and len(lines) == 1 and withdraw in lines:
        raise ValueError("No passages left")
    scores = dict(zip(lines, score_one(question, list(lines.values()), raw), strict=True))
    return sorted((k for k in lines if k != withdraw), key=lambda k: (-scores[k], digest(lines[k]), str(k)))
