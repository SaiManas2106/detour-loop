"""Generate the judge exercise from the captured searches and a local withdrawal replay."""
from functools import lru_cache
import json
from pathlib import Path
import tempfile

from fact_desk import FactDesk
from tools import witness_retrieval as search
from tools.witness_panel import capture, require


def workload():
    """Compare two queue policies for identical scripted events, including shared sources."""
    from tools.handoff_drill import prepare, exercise
    result = []
    with tempfile.TemporaryDirectory() as work:
        for rank in (1, 2, 3):
            path = Path(work)/str(rank)
            data, selected = prepare(path, rank)
            totals = dict(events=0, whole=0, affected=0, stale=0, shared=0)
            for line, facts in selected.items():
                parents = {k.split(".")[0] for k in facts}
                # Count the whole question independently of the recheck queue.
                both = sum(k.split(".")[0] in parents and "." in k for k in data["questions"])
                event = exercise(path, data, selected, line)
                require(event["rechecks"] + event["siblings"] == both, "Different question set")
                totals["whole"] += both
                totals["affected"] += event["rechecks"]
                totals["events"] += 1
                totals["stale"] += event["stale_rejected"]
                totals["shared"] += event["shared"]
            result.append(totals)
    all_rows = {k: sum(row[k] for row in result) for k in result[0]}
    require(all_rows == dict(events=105, whole=228, affected=120, stale=120, shared=15),
            "Recheck the business example")
    return [all_rows, *result]


@lru_cache(maxsize=1)
def build():
    data, labels, _ = search.locked()
    key = "W13"
    station = data["questions"][key]["station"]
    pool = data["pools"][station][0]
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "edition"
        table = search.ranking(data, path)
        stats = search.tally(table, labels, "meaning")
        whole, parts = search.choices(table, key, "meaning")
        split = [r[0] for r in parts]
        issuer, rule = split
        require(whole == ["orchard07", "orchard08"] and split == labels[key]["facts"]
                and split == ["orchard07", "orchard09"], "Voucher example changed")
        with FactDesk(path, mode="recorded", **data) as desk:
            for n, line in enumerate(split, 1):
                name = f"{key}.{n}"
                desk.cite(name, [line], desk.view(name)["token"])
            require(desk.event("remove", rule, 0, False) == ["W13.2"], "Unexpected affected facts")
        with FactDesk(path, mode="recorded", **data) as desk:
            after = desk.review(key)
            require(after["status"] == "recheck" and after["facts"][0]["evidence"] == [issuer]
                    and not after["facts"][1]["evidence"], "Incorrect withdrawal")
            desk.event("restore", rule, 1, True)
            require(desk.pending() == {"W13.2": []}, "Silent restoration")
    total = sum(None not in row["facts"] for row in labels.values())
    receipt = json.loads(search.RESULT.read_bytes())["resume"]
    require(total == 15 and stats["whole"] == 8 and stats["split"] == 14 and not stats["lost"]
            and stats["unsupported"] == 5 and receipt["reused"] == 60, "Reconcile retrieval claims")
    seat = sorted(k for k in labels if None not in labels[k]["facts"])
    coverage = {}
    for k in seat:
        first, per_part = search.choices(table, k, "meaning")
        goal = set(labels[k]["facts"])
        coverage[k] = [goal <= set(first), goal <= set(sum(per_part, []))]
    return dict(workload=workload(), whole=whole, split=split, query=data["questions"][key]["query"],
                text={i: pool[i]["text"] for i in sorted(set(whole + split))}, coverage=coverage,
                missing=stats["unsupported"], total=total, all=len(labels), reused=receipt["reused"])
