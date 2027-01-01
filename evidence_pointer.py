"""Independent, read-only suggestion. It never writes to the editor or changes a prompt."""
from dataclasses import dataclass
import math

import evidence_scope as scope
from condition_review import condition_text
from response_review import conflicts
from semantic_review import LIMIT, MARGIN, pair


@dataclass(frozen=True)
class Hint:
    line: object
    votes: tuple


def locate(question, lines, scores, margins):
    """Ask the reader, relevance scorer and QNLI model separately. An exact tie casts no vote."""
    if not 2 <= len(lines) <= LIMIT or lines.keys() != scores.keys() or lines.keys() != margins.keys():
        raise ValueError("Compare the same complete draft, with at least two lines")
    values = {}
    for key in lines:
        margin = margins[key]
        if type(margin) not in (float, int) or not math.isfinite(margin):
            raise ValueError("Missing or invalid reader evidence")
        values[key] = (*pair(scores[key]), margin)

    # Rank within each family. Logits from different tasks are never added or averaged.
    support, strong = {}, set()
    for i, name in enumerate(("question", "relevance", "answer span")):
        order = sorted(values, key=lambda k: values[k][i], reverse=True)
        a, b = order[:2]
        gap = values[a][i] - values[b][i]
        if gap > 0:
            support.setdefault(a, []).append(name)
            if values[a][i] >= 0 and gap >= MARGIN:
                strong.add(a)
    for k, votes in support.items():
        if len(votes) < 2 or k not in strong:
            continue
        passage = lines[k]
        q, t = scope.normal(question), scope.normal(passage)
        if (conflicts(q, t) or not scope.target_present(question, passage)
                or scope.applicability(condition_text(question), condition_text(passage)).conflicts):
            return None
        return Hint(k, tuple(votes))
    return None
