"""Generate the judge exercise from the captured searches and a local withdrawal replay."""
from functools import lru_cache
import json
from pathlib import Path
import tempfile

from fact_desk import FactDesk
from tools import witness_retrieval as search
from tools.witness_panel import capture, require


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
    return dict(whole=whole, split=split, query=data["questions"][key]["query"],
                text={i: pool[i]["text"] for i in sorted(set(whole + split))}, coverage=coverage,
                missing=stats["unsupported"], total=total, all=len(labels), reused=receipt["reused"])
