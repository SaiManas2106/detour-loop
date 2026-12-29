from types import SimpleNamespace
import unittest

import engine
import revisions
from tools import recheck


def span(n, lift, target, lo, hi, explicit=True):
    return SimpleNamespace(alert=n, facility=lift, refs={target}, start=lo, end=hi,
                           explicit_end=explicit)


class ScheduleTests(unittest.TestCase):
    def test_first_contiguous_pair_includes_updated_revision_only(self):
        rows = [span(1, "5", "6", 10, 100), span(2, "6", "5", 20, 30),
                span(2, "6", "7", 30, 50), span(2, "6", "5", 51, 80),
                span(3, "6", "5", 12, 14, False)]
        [parts] = recheck.windows(rows)
        self.assertEqual([(a,b) for a,b,*_ in parts], [(20,30),(30,50)])

    def test_instant_at_end_and_outside_offset(self):
        row = dict(segments=[dict(start=59, end=60, desk=[0], clock=True, published=False)])
        self.assertIsNone(recheck.delay(row, period=60))
        self.assertEqual(recheck.delay(row, period=60, offset=59), 0)
        self.assertEqual(recheck.delay(row), 0)
        self.assertIsNone(recheck.delay(row, lag=1))
        self.assertIsNone(recheck.delay(row, clock=False))

    def test_recheck_uses_revised_state(self):
        item = dict(segments=[dict(start=5,end=10,desk=[0],clock=False,published=True),
                              dict(start=10,end=30,desk=[],clock=False,published=True)])
        self.assertIsNone(recheck.delay(item, lag=5))
        self.assertEqual(recheck.delay(item, lag=4), 4)
        self.assertIsNone(recheck.delay(item, period=10))
        self.assertIsNone(recheck.measure([item])["fixed"]["60"]["median_seconds"])

    def test_matching_schedule_does_not_count_an_engine_miss(self):
        item = dict(segments=[dict(start=60,end=80,clock=True,published=False,desk=[])])
        self.assertIsNone(recheck.delay(item))
        self.assertIsNone(recheck.delay(item, period=60))

    def test_exact_start_ties_and_no_future_revision_or_withdrawal(self):
        a = dict(id="1", lift="301", modified=3, start=6, end=30, closed=12)
        b = dict(id="2", lift="302", modified=4, start=6, end=30)
        replacement = dict(a, modified=5, closed=None, start=20)
        case = [a, b, replacement]
        def reminder(t):
            return revisions.next_review(engine.snapshot(case, t), t)
        self.assertIsNone(reminder(2))
        self.assertEqual(reminder(4), {"at":6, "start":["301","302"], "end":[]})
        self.assertEqual(reminder(5)["start"], ["302"])
        self.assertEqual(reminder(6)["at"], 20)
        self.assertEqual(reminder(20)["end"], ["301","302"])
        self.assertIsNone(reminder(30))
        self.assertEqual(revisions.next_review(engine.snapshot([a], 6), 6)["at"], 30)
        self.assertIsNone(revisions.next_review(engine.snapshot([a], 12), 12))

    def test_open_unknown_invalid_and_overrides(self):
        a = dict(id="a", lift="90", modified=4, start=6, end=30)
        b = dict(a, id="b", lift="02", impact_start=12, impact_end=25)
        self.assertEqual(revisions.next_review(engine.snapshot([b], 8), 8)["at"], 12)
        for changes in (dict(end=None), dict(start=None), dict(end=3)):
            self.assertIsNone(revisions.next_review(engine.snapshot([dict(a, **changes)], 8), 8))
        self.assertEqual(revisions.next_review(engine.snapshot([a, b], 12), 12)["end"], ["02"])

    def test_aggregate_misses_when_second_direction_disappears(self):
        t = recheck.START
        item = dict(ids=[1, 2],lifts=["02","20"],segments=[
            dict(start=t+3,end=t+6,numeric=[0,1],desk=[0,1],clock=False,published=True),
            dict(start=t+6,end=t+400,numeric=[1],desk=[1],clock=False,published=True)])
        stats = recheck.summary({"pairs":[item]})
        self.assertEqual(stats["all"]["fixed"]["5"]["seen"], 1)
        self.assertEqual(stats["reciprocal_at_start"]["fixed"]["5"]["seen"], 0)
        self.assertRaises(ValueError, recheck.summary, {"pairs":[item,item]})
