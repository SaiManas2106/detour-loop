"""Show only editor decisions and work that actually reopened after a source event."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Fact:
    key: str
    question: str
    state: str
    evidence: tuple
    unavailable: tuple
    token: str


@dataclass(frozen=True)
class Handoff:
    parent: str
    question: str
    facts: tuple


def handoff(desk):
    """Read the whole pending queue at one revision, even if the connector is offline.

    A pending item stays pending when its source comes back. Its old references and
    cached search alternatives must never appear as evidence. Keep sibling facts
    for context. Recheck tokens are usable only at the same revision.
    """
    with desk._transaction():
        pending = desk.pending()
        jobs = []
        for parent, keys in desk.groups.items():
            if pending.keys().isdisjoint(keys):
                continue
            facts = []
            for key in keys:
                view = desk._read(key)
                state = view["state"]
                cited = view["cited"]
                if (state == "recheck") != (key in pending):
                    raise ValueError("Inconsistent pending queue")
                if state == "cited" and (not cited or not set(cited) <= set(view["available"])):
                    raise ValueError("A cited line is no longer available")
                facts.append(Fact(key, desk.questions[key]["query"], state,
                                  tuple(cited) if state == "cited" else (),
                                  tuple(pending.get(key, ())), view["token"]))
            jobs.append(Handoff(parent, desk.questions[parent]["query"], tuple(facts)))
        if {f.key for job in jobs for f in job.facts if f.state == "recheck"} != set(pending):
            raise ValueError("A pending fact is outside the question groups")
        return tuple(jobs)


def render(jobs):
    """Explicit local display only. Tokens and candidate rankings stay out of the report."""
    lines = []
    for job in jobs:
        lines.append(job.parent+" / "+job.question)
        for f in job.facts:
            if f.state == "cited":
                status = "Keep citation / "+", ".join(f.evidence)
            elif f.state == "recheck":
                status = ("Recheck / withdrawn "+", ".join(f.unavailable) if f.unavailable
                          else "Recheck / source restored, awaiting editor confirmation")
            else:
                status = "Open / no citation yet"
            lines.append(f"  {f.key} / {f.question} / {status}")
    return "\n".join(lines) or "No withdrawn citations need review."
