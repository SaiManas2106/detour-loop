"""Independent clock replay for the one-reviewer simulation. No volunteer responses."""
from collections import defaultdict
import copy
import json
import random
import unittest

from tools import review_capacity as capacity


def pair(key, *changes, scheduled=False):
    return dict(ids=[key, key+1], lifts=[str(key), str(key+1)], segments=[
        dict(start=a, end=b, published=bool(i) or not scheduled, clock=not i and scheduled,
             numeric=[0], desk=[0]) for i, (a, b) in enumerate(zip(changes, changes[1:]))
    ])


def ticking(pairs, cost, interval, offset, timer=True):
    """Advance seconds, expire jobs and process confirmations before dispatch."""
    timeline = defaultdict(dict)
    events = defaultdict(set)
    for row in pairs:
        k = tuple(row["ids"])
        for v, version in enumerate(row["segments"]):
            if version["published"] or (timer and version["clock"]):
                events[version["start"]].add(k)
            for t in range(version["start"], version["end"]):
                timeline[t][k] = v
    queue, done, accepted = {}, {}, {}
    attempts = defaultdict(list)
    active = None
    for t in range(min(timeline), max(timeline) + 2 + cost):
        visible = timeline[t]
        if active and active[0] == t:
            _, k, old = active
            if visible.get(k) == old:
                done[k] = "finished"
            elif k in visible:
                queue[k] = t
            else:
                done[k] = "changed"
            active = None
        for k in visible:
            triggered = (t-offset) % interval == 0 if interval else k in events[t]
            if triggered and k not in accepted:
                accepted[k] = queue[k] = t
        while not active and queue:
            k = min(queue, key=lambda x: (queue[x], x))
            del queue[k]
            if k not in visible:
                done[k] = "changed" if attempts[k] else "queued"
                continue
            attempts[k].append(t)
            if cost:
                active = (t + cost, k, visible[k])
            else:
                done[k] = "finished"
    return {tuple(r["ids"]): (done.get(tuple(r["ids"]), "unseen"), attempts[tuple(r["ids"])])
            for r in pairs}


class ReviewCapacityTest(unittest.TestCase):
    def setUp(self):
        self.t = 1600000000

    def test_strict_end_and_retry(self):
        t = self.t
        rows = [pair(1, t, t+3, t+8)]
        valid, = capacity.simulate(rows, 3, "starts")
        self.assertEqual([x["valid"] for x in valid["attempts"]], [False, True])
        invalid, = capacity.simulate(rows, 4, "starts")
        self.assertEqual(invalid["result"], "changed")
        self.assertEqual(capacity.totals([invalid])["invalid_seconds"], 8)

    def test_back_of_queue_and_tie_order(self):
        t = self.t
        rows = [pair(11, t, t+12), pair(1, t, t+1, t+9), pair(6, t+1, t+3)]
        second, first, expired = capacity.simulate(rows, 3, "starts")
        self.assertEqual(expired["result"], "queued")
        self.assertEqual([a["start"]-t for a in first["attempts"]], [0, 6])
        self.assertEqual(second["attempts"][0]["start"], t+3)
        self.assertEqual(first["result"], "changed")

    def test_queued_job_starts_on_latest_visible_revision(self):
        t = self.t
        rows = [pair(1, t, t+21), pair(3, t, t+1, t+9)]
        item = capacity.simulate(rows, 4, "starts")[1]
        self.assertEqual(item["attempts"][0]["version"], 1)
        self.assertEqual(item["result"], "finished")
        self.assertEqual(len(item["attempts"]), 1)

    def test_scheduled_start_without_publication(self):
        t = self.t
        rows = [pair(1, t, t+2, scheduled=True)]
        self.assertEqual(capacity.simulate(rows, 1, "publication")[0]["result"], "unseen")
        self.assertEqual(capacity.simulate(rows, 1, "starts")[0]["result"], "finished")

    def test_against_independent_per_second_clock(self):
        rng = random.Random(20261230)
        for _ in range(45):
            t = self.t
            rows = [pair(i, *sorted(rng.sample(range(t, t+40), rng.randrange(2, 6))),
                         scheduled=rng.choice([True, False])) for i in range(1, 13, 2)]
            rng.shuffle(rows)
            saved = copy.deepcopy(rows)
            for policy, period in capacity.PERIODS.items():
                lag = rng.choice([0, 1, 3, 5, 12])
                offset = (t+rng.randrange(35)) % period if period else 0
                expected = ticking(rows, lag, period, offset, policy != "publication")
                actual = capacity.simulate(rows, lag, policy, offset)
                self.assertEqual({tuple(x["ids"]): (x["result"], [a["start"] for a in x["attempts"]])
                                  for x in actual}, expected)
            self.assertEqual(rows, saved)

    def test_pinned_input_and_every_published_result(self):
        values = capacity.study()
        self.assertEqual(capacity.compact(values), json.loads(capacity.RESULTS.read_bytes()))
        for group, n in [("all", 19), ("reciprocal", 14)]:
            for t, runs in values[group].items():
                for case in runs.values():
                    self.assertEqual(sum(case[k] for k in ("finished", "changed", "queued", "unseen")), n)
                    self.assertEqual(case["invalid"] + case["finished"], case["attempts"])
                    self.assertEqual(case["invalid_seconds"], case["invalid"] * int(t))
                    self.assertTrue(case["low"] <= case["finished"] <= case["high"])
        main = values["all"]["300"]
        self.assertEqual([main[k]["finished"] for k in capacity.PERIODS], [16, 15, 15, 14, 12])
        self.assertEqual(main["starts"]["invalid"], 4)
        self.assertEqual(main["hour"]["queued"], 1)

    def test_reject_gap_duplicate_zero_evidence_and_bad_time(self):
        t = self.t
        row = pair(1, t, t+4)
        for seconds, offset in [(-1, 0), (False, 0), (1, 300)]:
            with self.assertRaises(ValueError):
                capacity.simulate([row], seconds, "5min", offset)
        with self.assertRaises(ValueError):
            capacity.simulate([row, row], 1, "starts")
        row["segments"][0]["desk"] = []
        with self.assertRaises(ValueError):
            capacity.simulate([row], 1, "starts")
        row = pair(1, t, t+2, t+6)
        row["segments"][1]["start"] += 1
        with self.assertRaises(ValueError):
            capacity.simulate([row], 1, "starts")
