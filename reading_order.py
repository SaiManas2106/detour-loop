"""An editor can request a first passage to inspect without accepting it as evidence."""
from dataclasses import dataclass
import math

from aligned_evidence import WEIGHTS, features
from citation_watch import digest
from passage_support import LEAD, WEIGHTS as PREVIOUS, features as original, linear


@dataclass(frozen=True)
class Reading:
    line: object
    strong: bool
    comparable: tuple


def inspect(question, lines, signals, alignment):
    """Compare two independent ordering methods. No source ranks, decisions or keys as input."""
    if len(lines) < 2 or set(lines) != set(alignment) or any(set(x) != set(lines) for x in signals):
        raise ValueError("Check current passages")
    scores, spans, checks, _ = signals
    if not all(isinstance(t, str) and t.strip() for t in lines.values()):
        raise ValueError("Missing source text")
    earlier = {k: linear(original(scores[k], spans[k]), PREVIOUS) for k in lines}
    aligned = {k: linear(features(question, text, scores[k], spans[k], checks[k], alignment[k]), WEIGHTS)
               for k, text in lines.items()}

    def choose(values):
        if not all(math.isfinite(x) for x in values.values()):
            raise ValueError("Invalid evidence")
        # No tie advantage for a posted reply. Identical texts can share a score.
        order = sorted(lines, key=lambda k: (-values[k], digest(lines[k]), str(k)))
        first = order[0]
        return Reading(first, values[first] >= LEAD, tuple(k for k in order if values[k] >= LEAD))
    return choose(earlier), choose(aligned)


def crosscheck(decision, reading, emit=print):
    """Only on explicit request. Never mutate the existing prompt, deferral or citation."""
    if decision.line is not None:
        emit("Inspect the existing proposal first.")
        return
    emit("Original decision remains / "+decision.status)
    emit("Manual reading order only. This passage may not answer the question.")
    emit("Read first / "+reading.line)
    if len(reading.comparable) > 1:
        emit("Also compare / "+", ".join(reading.comparable[1:]))
    elif not reading.strong:
        emit("Weak support. Check the original source or ask the operator.")
