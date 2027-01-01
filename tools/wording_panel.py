"""Sample unfamiliar English passenger questions without consulting a model or the answer key."""
import json
import re
from urllib.parse import urlsplit

from tools.booking_panel import panel, require
from tools.booking_audit import phrases

DEV = "23f47d4c8befa8437ad9b5548c2de09f25a4b90bb7c7791ebaf339a949908951"
HISTORY = "13bcb263933365b6eb49bb5f2761069ec7c82cfc1f1776f7ad2c5353a61df816"
SCREEN = re.compile(
    r"\b(?:if|unless|without|during|when|before|after|advance|with|allowed|require\w*|possible|"
    r"need|must|eligib\w*|access\w*|disabled|wheelchairs?|children|child|dogs?|pets?|luggage|"
    r"book\w*|reserv\w*|cancel\w*|print\w*|pay\w*|cash|cards?|late|miss\w*|change\w*)\b", re.I)


def earlier_sites():
    hosts = set()
    for path in panel.DATA.glob("*panel.json"):
        if path.name == "wording-panel.json":
            continue
        value = json.loads(path.read_bytes())
        if isinstance(value, dict) and isinstance(value.get("sources"), dict):
            hosts.update(urlsplit(u).hostname.removeprefix("www.") for u in value["sources"].values()
                         if isinstance(u, str) and u.startswith("https://"))
    return hosts


def history(folder):
    """Rebuild the historical material locally from matching copies of the original pages."""
    from tools.booking_audit import earlier_cases
    from tools import implication_eval
    for tag, q, texts, scores, labels in earlier_cases(folder, True):
        if tag == "rivals":
            continue
        if tag == "three":
            texts, scores, labels = texts[2:], scores[2:], labels[2:]
        yield tag, q, texts, scores, labels
    manifest, grouped = implication_eval.select(folder)
    require(manifest == json.loads(implication_eval.PANEL.read_bytes()), "Prior source changed")
    scores = json.loads(implication_eval.RECORD.read_bytes())
    key = json.loads(implication_eval.KEY.read_bytes())
    for site, batch in grouped.items():
        for i, (q, lines) in enumerate(batch):
            yield "development", q, lines[:2], scores[site][i]["scores"][:2], key["triples"][site][i][:2]
            yield "three", q, lines[2:], scores[site][i]["scores"][2:], key["triples"][site][i][2:]


def earlier(folder):
    ids = json.loads((folder / "faq91-earlier.json").read_bytes())
    records = json.loads((folder / "faq91-dev.json").read_bytes())
    return verified(ids, records)


def reconstruct(folder):
    from tools import implication_eval as old
    ids = old.earlier()
    p = old.locked()[0]
    ids.update(r["normalized"] for batch in p["panel"].values() for r in batch["rows"])
    records = list(history(folder))
    verified(ids, records)
    for name, value in (("earlier", sorted(ids)), ("dev", records)):
        with (folder / ("faq91-"+name+".json")).open("x", encoding="utf-8") as out:
            json.dump(value, out)


def digest(value):
    return panel.digest(json.dumps(value, separators=(",", ":")))


def verified(ids, records):
    grams = {g for _, q, *_ in records for g in phrases(q)}
    require(len({q for _, q, *_ in records}) == 1184 and len(set(ids)) == 1838 and len(grams) == 6674,
            "Question history changed")
    require(digest(records) == DEV and digest([sorted(ids), sorted(grams)]) == HISTORY, "Historical archive changed")
    return set(ids), grams, records


def sample(items, ids, history):
    pool, local, seen, skipped = [], set(), set(), []
    for pos, q, a in items:
        signature = panel.digest(panel.older.normalize(q))
        reason = ("repeat" if signature in ids or signature in local or a in seen else
                  "empty" if not q or not a else "long" if len(q) > 2048 or len(a) > 4096 else None)
        if reason:
            skipped.append([pos, reason])
            continue
        local.add(signature)
        seen.add(a)
        pool.append((pos, q, a, signature))
        if len(pool) == 60:
            break

    accepted, grams, overlap, short = [], set(), 0, 0
    for ix, (_, q, _, _) in enumerate(pool):
        group = "focus" if SCREEN.search(q) else "control"
        current = phrases(q)
        if not current:
            short += 1
        elif current & (history | grams):
            overlap += 1
        else:
            accepted.append((ix, group))
            grams.update(current)
    # Reserve room for two controls, filling unused slots from either group.
    priority = [x for x in accepted if x[1] == "focus"][:8] + [x for x in accepted if x[1] == "control"][:2]
    selected = sorted((priority + [x for x in accepted if x not in priority])[:10])
    passages = {i: {"text": a} for i, (_, _, a, _) in enumerate(pool)}
    used, rows, pairs, new = {"focus": 0, "control": 0}, [], [], set()
    for index, group in selected:
        if len(pool) < 3:
            break
        pos, q, a, sig = pool[index]
        new.update(phrases(q))
        candidates = [r["id"] for r in panel.wide_eval.bm25(q, passages) if r["id"] != index]
        other, _, alt, _ = pool[candidates[0]]
        third, _, another, _ = pool[candidates[1]]
        rows.append(dict(position=pos, group=group, normalized=sig, q=panel.digest(q), a=panel.digest(a),
                         rival_position=other, rival=panel.digest(alt), another_position=third,
                         another=panel.digest(another)))
        pairs.append((q, [a, alt, another]))
        used[group] += 1
    return (dict(pool=len(pool), skips=skipped, counts=used, short=short, overlap=overlap,
                 eligible=len(accepted), rows=rows), pairs, local, new)
