"""Prospective transport FAQ sample. Selection has no access to scores or sufficiency judgments."""
import re

from tools import subject_eval as previous
from tools.detail_panel import panel, require
from tools.policy_panel import MAX_POOL, MAX_CONTROL, MAX_FOCUS

SCREEN = re.compile(
    r"\b(?:book(?:ings?|ed)?|pre[ -]?book\w*|reserv\w*|cancel\w*|advance|walk[ -]?ups?|amend\w*|"
    r"rebook\w*|reschedul\w*|refund\w*|change (?:my|a|the|our) (?:ticket|date|trip)|on the day)\b", re.I)


def earlier():
    known = previous.earlier()
    known.update(row["normalized"] for value in previous.locked()[0]["panel"].values() for row in value["rows"])
    require(len(known) == 1621, "Changed earlier question pool")
    return known


def sample(items, history):
    pool, local, seen, skips, positions = [], set(), set(), [], set()
    for pos, q, a in items:
        require(pos not in positions, "Repeated position")
        positions.add(pos)
        digest = panel.digest(panel.older.normalize(q))
        reason = ("duplicate question" if digest in history or digest in local else "duplicate answer" if a in seen
                  else "empty" if not q or not a else "long" if len(q) > 2048 or len(a) > 4096 else None)
        if reason:
            skips.append([pos, reason])
            continue
        local.add(digest)
        seen.add(a)
        pool.append((pos, q, a, digest))
        if len(pool) == MAX_POOL:
            break

    used, rows, pairs = {"focus": 0, "control": 0}, [], []
    answers = {i: {"text": a} for i, (_, _, a, _) in enumerate(pool)}
    for index, (pos, q, a, digest) in enumerate(pool):
        group = "focus" if SCREEN.search(q) else "control"
        if used[group] >= (MAX_FOCUS if group == "focus" else MAX_CONTROL) or len(pool) < 3:
            continue
        used[group] += 1
        others = [item["id"] for item in panel.wide_eval.bm25(q, answers) if item["id"] != index]
        other, _, alt, _ = pool[others[0]]
        last, _, third, _ = pool[others[1]]
        rows.append(dict(position=pos, group=group, normalized=digest, q=panel.digest(q),
                         a=panel.digest(a), rival_position=other, rival=panel.digest(alt),
                         another_position=last, another=panel.digest(third)))
        pairs.append((q, [a, alt, third]))
    return dict(pool=len(pool), skips=skips, counts=used, rows=rows), pairs, local
