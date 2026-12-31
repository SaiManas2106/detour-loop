"""A second source to inspect, never a veto. Decisions use independent question/passage scores."""
from dataclasses import dataclass
import math

from evidence_check import assess

MARGIN = 3.0
LIMIT = 32


def pair(value):
    if (not isinstance(value, (tuple, list)) or len(value) != 2 or
            any(type(n) not in (int, float) or not math.isfinite(n) for n in value)):
        raise ValueError("Both model scores must be finite")
    return tuple(value)


def stronger(current, other):
    """Both scores must improve. One comparison must cross zero by at least three logit units."""
    comparisons = tuple(zip(pair(current), pair(other)))
    return (all(a < b for a, b in comparisons) and
            any(a <= 0 <= b and b-a >= MARGIN for a, b in comparisons))


def suggest(scores, selected):
    """Preserve all proposed evidence. Compare against the strongest selected score in each model."""
    ids = tuple(selected)
    if not ids or not set(ids) <= scores.keys() or len(set(ids)) != len(ids):
        raise ValueError("Choose distinct current sources")
    valid = {line: pair(s) for line, s in scores.items()}
    strongest = tuple(map(max, zip(*(valid[i] for i in ids))))
    options = [k for k, s in valid.items() if k not in ids and stronger(strongest, s)]
    # Prefer the highest passage ranking score. Exact ties keep draft order.
    return max(options, key=lambda k: valid[k][1], default=None)


def preference(first, second):
    if stronger(second, first):
        return "first"
    if stronger(first, second):
        return "second"
    return "abstain"


@dataclass(frozen=True)
class Review:
    action: str
    missing: tuple
    selected: tuple
    expanded: tuple
    compare: str | None

    @property
    def visible(self):
        return self.selected + self.expanded + ((self.compare,) if self.compare is not None else ())


def evaluate(question, active, selected, scores):
    """A missing-detail warning always survives. No autonomous evidence replacement or approval."""
    ids = tuple(selected)
    if not ids or len(ids) != len(set(ids)) or not set(ids) <= active.keys():
        raise ValueError("Choose distinct current sources")
    if set(scores) != active.keys() or not 1 <= len(active) <= LIMIT:
        raise ValueError("Use one complete current draft")
    check = assess(question, active, ids)
    extra = tuple(dict.fromkeys(k for label in check.outside for k in check.cues[label]))
    # Include existing expansions before deciding if another source is worth opening.
    alternative = suggest({k: scores[k] for k in active}, ids+extra)
    return Review(check.action, check.missing, ids, extra, alternative)


class Verifier:
    """In-memory only. One exact question and source snapshot at a time, invalidated on any edit."""
    def __init__(self, models):
        self.models = tuple(models)
        if len(self.models) != 2:
            raise ValueError("Require the two different scorers")
        self._last = None

    @classmethod
    def open(cls, directory):
        from semantic_models import LocalModel
        return cls(LocalModel(directory, name) for name in ("qnli", "mini"))

    def scores(self, question, active):
        if not isinstance(active, dict) or not 1 <= len(active) <= LIMIT:
            raise ValueError("Check the draft size")
        snapshot = (question, tuple(active.items()))
        if self._last is None or self._last[0] != snapshot:
            self._last = None
            rows = {k: pair([model(question, text) for model in self.models]) for k, text in snapshot[1]}
            self._last = (snapshot, rows)
        return self._last[1].copy()

    def check(self, question, active, selected):
        return evaluate(question, active, selected, self.scores(question, active))
