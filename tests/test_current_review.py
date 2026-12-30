"""Independent clock checks for continuous version-specific review."""
from collections import defaultdict
import json
import random
import unittest

from tools import current_review as current
from tools import review_capacity as first


def example(i, *times, scheduled=False):
    return dict(ids=[i, i+1], lifts=[str(i), str(i+1)], segments=[
        dict(start=a, end=b, published=bool(n) or not scheduled, clock=not n and scheduled,
             numeric=[0], desk=[0]) for n, (a, b) in enumerate(zip(times, times[1:]))
    ])


def ticking(pairs, cost, *, period=0, offset=0, lag=0, once=False):
    """Tick every second with no access to future segment ends at dispatch."""
    visible, changes, logs = defaultdict(dict), defaultdict(set), {}
    for pair in pairs:
        k = tuple(pair["ids"])
        logs[k] = []
        for i, s in enumerate(pair["segments"]):
            if s["published"] or s["clock"]:
                changes[s["start"]+lag].add(k)
            for t in range(s["start"], s["end"]):
                visible[t][k] = i
    seen, queued, busy = {}, {}, None
    for t in range(min(visible), max(visible)+cost+2):
        versions = visible[t]
        if busy and t == logs[busy][-1]["end"]:
            attempt = logs[busy][-1]
            attempt["valid"] = attempt["version"] == versions.get(busy)
            if attempt["valid"]:
                seen[busy] = attempt["version"]
            elif busy in versions:
                queued[busy] = t
            busy = None
        for k in versions:
            if k == busy or (k in seen and (once or seen[k] == versions[k])):
                continue
            if ((t-offset) % period == 0 if period else k in changes[t]):
                queued.setdefault(k, t)
        while not busy and queued:
            k = min(queued, key=lambda x: (queued[x], x))
            ready = queued.pop(k)
            if k not in versions:
                continue
            logs[k].append(dict(ready=ready, start=t, end=t+cost, version=versions[k]))
            if cost:
                busy = k
            else:
                logs[k][-1]["valid"] = True
                seen[k] = versions[k]
    return logs


class CurrentReviewTest(unittest.TestCase):
    t = 1600000000

    def test_expire_even_after_a_good_read_and_reopen(self):
        t = self.t
        pairs = [example(1, t, t+10, t+30)]
        for once, expected in ((True, [t+3, None]), (False, [t+3, t+13])):
            stats, rows = current.measure(pairs, current.replay(pairs, 3, once=once))
            self.assertEqual(rows[0]["confirmed"], expected)
            self.assertEqual(stats["reviewed_seconds"], 7 if once else 24)
            self.assertEqual(stats["last"], int(not once))
            self.assertEqual(stats["ever"], 1)

    def test_busy_retries_boundary_and_fairness(self):
        t = self.t
        items = [example(1, t, t+5, t+7, t+45), example(5, t, t+3, t+17)]
        logs = current.replay(items, 5)
        self.assertEqual(logs, ticking(items, 5))
        self.assertEqual([x["start"]-t for x in logs[1, 2]], [0, 10])
        self.assertEqual(logs[5, 6][0]["version"], 1)
        self.assertEqual(current.measure(items, logs)[0]["invalid_seconds"], 5)

    def test_consecutive_failures_and_late_notifications(self):
        t = self.t
        items = [example(1, t, t+2, t+6, t+19, scheduled=True)]
        stats, rows = current.measure(items, current.replay(items, 4))
        self.assertEqual(rows[0]["confirmed"], [None, None, t+12])
        self.assertEqual(stats["invalid_seconds"], 8)
        delayed = current.replay(items, 4, lag=7)
        self.assertEqual(len(delayed[1, 2]), 1)
        self.assertEqual(delayed[1, 2][0]["version"], 2)
        self.assertEqual(current.replay(items, 4, lag=19)[1, 2], [])

    def test_poll_waits_for_tick_and_average_weights_pairs_equally(self):
        t = self.t
        items = [example(1, t, t+20, t+22, t+30), example(5, t+31, t+32)]
        logs = current.replay(items, 2, period=10)
        stats, rows = current.measure(items, logs)
        # Second read finishes exactly at a revision. The editor retries immediately.
        self.assertEqual(rows[0]["confirmed"], [t+2, None, t+24])
        self.assertEqual(stats["mean_percent"], 40)
        self.assertEqual(stats["total_seconds"], 31)
        self.assertEqual(stats["reviewed_seconds"], 24)
        self.assertEqual(current.replay(items, 1, period=10, offset=8)[1, 2][1]["start"], t+28)

    def test_transitive_identity_and_impossible_schedules(self):
        items = [example(i, self.t, self.t+4) for i in [3, 1, 9, 2]]
        self.assertEqual(current.components(items), [[1, 2, 3, 4], [9, 10]])
        for options in [dict(period=3, lag=1), dict(lag=-1), dict(offset=1), dict(period=True)]:
            with self.assertRaises(ValueError):
                current.replay(items, 5, **options)
        with self.assertRaises(ValueError):
            current.replay(items * 2, 5)

    def test_against_independent_clock(self):
        rng = random.Random(302612)
        for _ in range(60):
            pairs = [example(i, *sorted(rng.sample(range(self.t, self.t+48), rng.randrange(2, 7))),
                             scheduled=rng.choice([True, False])) for i in range(1, 12, 2)]
            cost = rng.randrange(10)
            for opts in ({}, dict(once=True), dict(lag=rng.randrange(1, 17)),
                         dict(period=5, offset=rng.randrange(5)), dict(period=9, offset=rng.randrange(9))):
                self.assertEqual(current.replay(pairs, cost, **opts), ticking(pairs, cost, **opts))

    def test_original_attempts_and_recorded_summary(self):
        for pairs in first.cohorts().values():
            for seconds in first.BUDGETS:
                for name in ("starts", "5min", "hour"):
                    logs = current.replay(pairs, seconds, period=first.PERIODS[name], once=True)
                    for original in first.simulate(pairs, seconds, name):
                        self.assertEqual(logs[tuple(original["ids"])], original["attempts"])
        report = current.study()
        self.assertEqual(report, json.loads(current.OUTPUT.read_bytes()))
        for cohort in report["results"].values():
            for seconds, sample in cohort.items():
                for stats in sample["policies"].values():
                    self.assertLessEqual(stats["finished"], stats["versions"])
                    self.assertLessEqual(stats["reviewed_seconds"], stats["total_seconds"])
                    self.assertEqual(stats["work_seconds"] - stats["invalid_seconds"],
                                     stats["finished"] * int(seconds))
                for name in ("5min", "hour"):
                    self.assertEqual(sample["offsets"][name][0], sample["policies"][name]["mean_percent"])
