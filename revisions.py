"""Explain movements between two visible snapshots. Never consult a future row."""
from collections import defaultdict


def groups(rows):
    by_id = defaultdict(list)
    for row in rows:
        by_id[str(row['id'])].append(row)
    return by_id


def explain(before, after):
    """Emit one change per affected notice. Never infer service restoration."""
    prior, current = groups(before), groups(after)
    changes = []
    for key in sorted(prior.keys() | current.keys()):
        old, new = prior.get(key, []), current.get(key, [])
        if len(old) > 1 or len(new) > 1:
            changes.append(dict(id=key, lift=None, previous=None, state=None, fields=["ambiguous"]))
            continue
        a, b = old[0] if old else None, new[0] if new else None
        fields = []
        if not a:
            fields.append("appeared")
        elif not b:
            fields.append("missing")
        else:
            for field, names in (
                    ("identity", ("lift",)),
                    ("wording", ("header", "text")),
                    ("window", ("start", "end", "impact_start", "impact_end", "certainty")),
                    ("withdrawal", ("closed",)),
                    ("state", ("state",))):
                if any(a.get(k) != b.get(k) for k in names):
                    fields.append(field)
            if not fields and a["modified"] != b["modified"]:
                fields.append("metadata")
        if fields:
            changes.append(dict(id=key, lift=(b or a)["lift"], previous=a and a["state"],
                                state=b and b["state"], fields=fields))
    return changes


def task(fields):
    """What needs a second look? Timing checks survive alongside changed wording."""
    if fields == ["metadata"]:
        return "log"
    if fields and set(fields) <= {"state", "window", "withdrawal"}:
        return "timing"
    # Missing, new, ambiguous and unknown changes all require the original.
    return "read"


def queue(before, after):
    """Preserve the complete list and reasons, including version-only changes."""
    return [dict(change, task=task(change["fields"])) for change in explain(before, after)]
