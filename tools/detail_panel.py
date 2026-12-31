"""Sample a public FAQ and two competing answers in page order, without model or label access."""
from tools import fare_recheck as prior
from tools.policy_panel import panel, require, sample as primary


def earlier():
    history = prior.earlier()
    history.update(r["normalized"] for batch in prior.locked()["panel"].values() for r in batch["rows"])
    require(len(history) == 1289, "Changed historical coverage")
    return history


def sample(items, history):
    items = list(items)
    require(len({i for i, _, _ in items}) == len(items), "Repeated source position")
    record, pairs, new = primary(items, history)
    skip = {i for i, _ in record["skips"]}
    pool = [(i, a) for i, _, a in items if i not in skip][:record["pool"]]
    require(len(pool) >= 3, "Need two distinct alternatives")
    answers = {i: {"text": a} for i, (_, a) in enumerate(pool)}
    for row, (q, passages) in zip(record["rows"], pairs, strict=True):
        first, second = [pool[x["id"]] for x in panel.wide_eval.bm25(q, answers)
                         if pool[x["id"]][0] != row["position"]][:2]
        require(first == (row["rival_position"], passages[1]), "Different primary comparison")
        row.update(another_position=second[0], another=panel.digest(second[1]))
        passages.append(second[1])
    return record, pairs, new
