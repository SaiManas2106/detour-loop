"""Supplementary leads for editorial review. This module cannot change a hold."""
from functools import lru_cache
import re

import map_reader

EQUIPMENT = re.compile(r"\b(?:lift|elevator)s?\b", re.I)


@lru_cache(maxsize=1)
def _weights():
    return map_reader.load()


def additional(state, drafts):
    """Offer one more description if both search slots repeat explicit matches.

    The reader checks for any *mention*, including a warning or a conflicting
    number below its recommendation threshold. A missing ID is a question
    for an editor. The original annotation and raw ranks remain intact.
    """
    if not state["conflicts"]:
        return []
    ranked = sorted((d for d in drafts if d.get("retrieval")),
                    key=lambda d: d["retrieval"]["position"])
    if (len(ranked) < 3 or [d["retrieval"]["position"] for d in ranked] != list(range(1, len(ranked)+1))
            or len({d["id"] for d in ranked}) != len(ranked)
            or not all(d["basis"] in ("place", "number") for d in ranked[:2])):
        return []
    for line in ranked[2:]:
        text = line["text"]
        if line["action"] != "unchanged" or not EQUIPMENT.search(text):
            continue
        if not text.strip() or len(text) > 16000:
            continue
        if map_reader.predict(text, _weights())["scores"]:
            continue
        return [dict(id=line["id"], rank=line["retrieval"]["position"],
                     reason="Both leading results already match. Check which lift this description means.")]
    return []
