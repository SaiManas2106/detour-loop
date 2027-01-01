"""Replay withdrawals with the real local queue and recorded Pinecone candidates. Offline only."""
import argparse
from collections import defaultdict, Counter
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fact_desk import FactDesk
from review_handoff import handoff, render
from tools import witness_panel as panel
from tools.witness_panel import require


def prepare(path, rank_number):
    panel.main.pinned(panel.PINS)
    data = panel.capture.prepare()
    hits = json.loads(panel.RESULT.read_bytes())["collect"]
    panel.capture.collect(path, data, "recorded", lambda q, *_: hits[q["id"]])
    selected = defaultdict(set)
    # Choose the same rank for each part to exercise the bookkeeping. These are
    # scripted selections, not a judgment of correctness or an editor study.
    with FactDesk(path, mode="recorded", **data) as desk:
        for parent in desk.groups:
            for part in desk.review(parent)["facts"]:
                line = part["order"]["meaning"][rank_number-1]
                desk.cite(part["id"], [line], part["token"])
                selected[line].add(part["id"])
    return data, selected


def exercise(path, data, selected, line, emit=None):
    impacted = selected[line]
    origin = {k: i for i, group in selected.items() for k in group}
    with FactDesk(path, mode="recorded", **data) as desk:
        old = {key: desk._read(key)["token"] for key in impacted}
        require(not handoff(desk), "Unexpected pending entry")
        require(set(desk.event("remove-"+line, line, 0, False)) == impacted, "Incorrect work list")
        require(not desk.event("remove-"+line, line, 0, False), "Duplicate event reopened work")

    # Reopen the book with no search callback and inspect the whole queue.
    with FactDesk(path, mode="recorded", **data) as desk:
        pending = handoff(desk)
        if emit:
            emit(render(pending))
        facts = {f.key: f for job in pending for f in job.facts}
        require({job.parent for job in pending} == {k.split(".")[0] for k in impacted},
                "Unrelated or missing question")
        require({k for k, f in facts.items() if f.state == "recheck"} == impacted,
                "Wrong reopened citations")
        for key, fact in facts.items():
            if key in impacted:
                require(fact.unavailable == (line,) and not fact.evidence, "Replacement leaked")
                try:
                    desk.cite(key, [line], old[key])
                except ValueError as exc:
                    require(str(exc) == "Stale review", "Wrong revision error")
                else:
                    raise ValueError("Accepted outdated citation")
            else:
                require(fact.evidence == (origin[key],), "Unaffected fact changed")
        desk.event("return-"+line, line, 1, True)

    with FactDesk(path, mode="recorded", **data) as desk:
        restored = handoff(desk)
        if emit:
            emit(render(restored))
        still = {f.key: f for job in restored for f in job.facts if f.state == "recheck"}
        require(still.keys() == impacted, "A restored line was silently accepted")
        for key, f in still.items():
            require(not f.evidence and not f.unavailable and f.token != facts[key].token,
                    "Unexpected evidence or stale token on restoration")
            desk.cite(key, [line], f.token)
        require(not handoff(desk), "Confirmation failed")
    return Counter(withdrawals=1, rechecks=len(impacted), siblings=len(facts)-len(impacted),
                   shared=int(len(impacted)>1), stale_rejected=len(impacted))


def run(example=False):
    totals = Counter()
    with tempfile.TemporaryDirectory() as work:
        for rank in ((1,) if example else (1, 2, 3)):
            path = Path(work)/str(rank)
            data, selected = prepare(path, rank)
            if example:
                print("Fictional script / recorded ranks / local restart / no live search")
                line = next(k for k, group in selected.items() if "W13.2" in group)
                return exercise(path, data, selected, line, print)
            for line in selected:
                totals.update(exercise(path, data, selected, line))
    require(totals["rechecks"] == totals["stale_rejected"] == 120, "Incomplete withdrawal drill")
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--example", action="store_true", help="Follow both parts of the voucher question")
    print(dict(run(parser.parse_args().example)))
