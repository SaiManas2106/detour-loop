"""Prevent an unescorted work instruction from becoming passenger advice."""
import clause_model as cm


def allowed(keys):
    """Minimum evidence needed even when the trained leaf looks certain."""
    active = set(keys)
    if active & {"uncertain", "prohibition", "return"}:
        return set()
    roles = set()
    if "fault" in active:
        return {"closed"}
    if "freight" in active:
        roles.add("goods")
    if "crew" in active and "escort" not in active:
        roles.add("staff")
    if not roles and active & {"substitute", "action"}:
        roles.add("ride")
    return roles


def rules(keys):
    roles = allowed(keys)
    return next(iter(roles)) if len(roles) == 1 else "other"


def select(keys, weights=None):
    """Preserve the learner for ordinary messages and limit audience overrides."""
    role = cm.classify(keys, weights)
    compatible = allowed(keys)
    if role in compatible:
        return role
    if len(compatible) == 1 and {"crew", "freight"}.intersection(keys):
        return next(iter(compatible))
    return "other"
