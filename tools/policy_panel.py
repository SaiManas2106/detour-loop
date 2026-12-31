"""Question sampling locked before finding operators. No decision or model calls."""
import re
from tools import answer_eval as previous

panel = previous.panel
require = panel.require
MAX_POOL = 60
MAX_FOCUS = 12
MAX_CONTROL = 4
SCREEN = re.compile(
    r"\b(?:discount\w*|concession\w*|reduced|half[ -](?:price|fare)|free|include\w*|inclusion\w*|exclude\w*|"
    r"cover(?:s|ed)?|comes? with|part of|eligib\w*|entitled|qualif\w*|who can|who may|appl(?:y|ying|ication\w*)|"
    r"proof|documents?|minimum age|how old|senior\w*|student\w*|pensioners?|children|child|disab\w*|"
    r"book(?:ings?|ed)?|pre[ -]?book\w*|reserv\w*|cancel\w*|advance|walk[ -]?up|amend\w*|reschedul\w*)\b", re.I)


def earlier():
    known = previous.earlier()
    known.update(row["normalized"] for value in previous.locked()["panel"].values() for row in value["rows"])
    require(len(known) == 1088, "Unexpected prior coverage")
    return known


def sample(items, history):
    pool, local, seen, skips = [], set(), set(), []
    for pos, q, a in items:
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
        if used[group] >= (MAX_FOCUS if group == "focus" else MAX_CONTROL) or len(pool) < 2:
            continue
        used[group] += 1
        rival = next(item["id"] for item in panel.wide_eval.bm25(q, answers) if item["id"] != index)
        other, _, alt, _ = pool[rival]
        rows.append(dict(position=pos, group=group, normalized=digest, q=panel.digest(q),
                         a=panel.digest(a), rival_position=other, rival=panel.digest(alt)))
        pairs.append((q, [a, alt]))
    return dict(pool=len(pool), skips=skips, counts=used, rows=rows), pairs, local
