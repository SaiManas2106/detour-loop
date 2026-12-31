"""Separate discount-only sampling screen. Does not read scores or call the editor."""
import re
from tools import fare_eval

DISCOUNT = re.compile(r"\b(?:discount\w*|concession\w*|(?:half|reduced|lower|special)[ -](?:fares?|price\w*|rates?|tickets?|pass(?:es)?)|savings?|promo codes?|promotional codes?)\b", re.I)


def earlier():
    history = fare_eval.earlier()
    history.update(r["normalized"] for batch in fare_eval.locked()["panel"].values() for r in batch["rows"])
    fare_eval.require(len(history) == 1182, "Changed questions")
    return history


def sample(items, history):
    # The first twelve broad matches can omit later discounts. Inspect the same first 60 eligible pairs.
    panel = fare_eval.panel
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
        if len(pool) == 60:
            break
    rows, pairs = [], []
    answers = {i: {"text": a} for i, (_, _, a, _) in enumerate(pool)}
    for index, (pos, q, a, digest) in enumerate(pool):
        if not DISCOUNT.search(q) or len(answers) < 2:
            continue
        rival = next(item["id"] for item in panel.wide_eval.bm25(q, answers) if item["id"] != index)
        other, _, alt, _ = pool[rival]
        rows.append(dict(position=pos, group="focus", normalized=digest, q=panel.digest(q),
                         a=panel.digest(a), rival_position=other, rival=panel.digest(alt)))
        pairs.append((q, [a, alt]))
        if len(rows) == 8:
            break
    return dict(pool=len(pool), skips=skips, counts={"focus": len(rows)}, rows=rows), pairs, local
