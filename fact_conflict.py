"""Require evidence of a mismatch before withholding an earlier suggestion."""
from answer_form import evaluate as previous
from evidence_scope import normal
from fact_evidence import LINK, examine, mentioned, subjects
from passage_support import Decision


def compare(question, lines, signals):
    """Preserve the visible candidate on silence or an unrecognized phrase."""
    original = previous(question, lines, *signals)
    if original.line is None:
        return original, None
    evidence = examine(question, lines[original.line])
    t = normal(lines[original.line])
    # A missing word is weak evidence. Require a competing subject, a referral in
    # place of the requested value, or a specific value attached to a different subject.
    if evidence.state == "subject_missing":
        competing = subjects(t)
        if competing and not set(evidence.subjects) & mentioned(t):
            return Decision("abstain", basis="other_subject"), evidence
    if evidence.state in ("referral_only", "different_fact_subject"):
        return Decision("abstain", basis=evidence.state), evidence
    if evidence.state == "fact_missing" and LINK.search(t):
        return Decision("abstain", basis="referral_missing_value"), evidence
    return original, evidence
