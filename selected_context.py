"""An unrelated deletion cannot, on its own, be evidence against a new suggestion."""
from context_guard import verify
from passage_support import Decision


def after_selection(result, removed):
    """Only flag a genuine replacement. A weak candidate need not imply a missing answer."""
    if result.prior.line != removed or result.checked == result.current:
        return result.current
    if result.current.line is None or result.current.line == removed or not result.reasons:
        raise ValueError("Check the old and current selection")
    return Decision("abstain", basis="confirm_replacement")


def compare(question, lines, signals, labels, removed, lead=""):
    result = verify(question, lines, signals, labels, removed, lead)
    return result, after_selection(result, removed)
