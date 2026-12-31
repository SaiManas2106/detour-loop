from copy import deepcopy
from io import StringIO
import json
from unittest import TestCase
from xml.etree import ElementTree

from review_clock import ReviewClock, process
from tools import clock_audit as audit


def notice(at=5, key="a", **fields):
    return dict(dict(id=key, modified=at, lift="71", start=10, end=20), **fields)


class ClockTests(TestCase):
    def test_start_then_end_in_one_jump(self):
        clock = ReviewClock()
        self.assertEqual(clock.advance(5, [notice()])[0]["state"], "scheduled")
        self.assertEqual(clock.next_due(), 10)
        self.assertEqual(clock.advance(9), [])
        events = clock.advance(40)
        self.assertEqual([(r["at"], r["state"], r["fields"], r["task"]) for r in events],
                         [(10, "active", ["state"], "timing"), (20, "elapsed", ["state"], "timing")])
        self.assertIsNone(clock.next_due())
        self.assertEqual(clock.advance(41), [])

    def test_source_has_priority_only_for_its_own_alert(self):
        clock = ReviewClock()
        clock.advance(5, [notice(key="b"), notice()])
        rows = clock.advance(10, [notice(10, start=30, end=50)])
        self.assertEqual([(r["id"], r["trigger"], r["state"]) for r in rows],
                         [("a", "source", "scheduled"), ("b", "clock", "active")])
        self.assertEqual(clock.next_due(), 20)
        rows = clock.advance(20, [notice(20, "b", closed=20)])
        self.assertEqual([(r["id"], r["state"]) for r in rows], [("b", "withdrawn")])
        self.assertEqual(clock.next_due(), 30)
        self.assertEqual([r["at"] for r in clock.advance(60)], [30, 50])

    def test_same_reminder_replaced_extended_cancelled_and_restored(self):
        c = ReviewClock()
        c.advance(5, [notice()])
        for t, new_end in [(6, 25), (7, 25), (8, 20)]:
            c.advance(t, [notice(t, end=new_end)])
        self.assertEqual([r["at"] for r in c.advance(10)], [10])
        self.assertEqual(c.advance(11, [notice(11)])[0]["task"], "log")
        c.advance(12, [notice(12, closed=12)])
        self.assertIsNone(c.next_due())
        c.advance(13, [notice(13)])
        self.assertEqual([r["at"] for r in c.advance(30)], [20])

    def test_partial_or_invalid_windows_never_create_end_times(self):
        c = ReviewClock()
        initial = c.advance(5, [notice(end=None), notice(key="b", start=None),
                                notice(key="c", start=14, end=14), notice(key="d", start=20, end=19)])
        self.assertEqual([r["state"] for r in initial], ["scheduled", "unknown", "unknown", "unknown"])
        self.assertEqual([r["state"] for r in c.advance(100)], ["open"])
        self.assertIsNone(c.next_due())

    def test_validation_is_atomic_and_does_not_consume_a_due_event(self):
        c = ReviewClock()
        c.advance(5, [notice()])
        for time, batch in [
            (5, []), (4, []), (True, []), (11, [notice(11), notice(11)]),
            (11, [notice(11), notice(11, "b", closed=12)]), (11, [notice(12)]),
            (11, [notice(11, start=True)]), (11, [notice(11, lift="")]),
            (11, [notice(11, key="")]), (11, [notice(11, impact_end=2.2)]),
        ]:
            with self.subTest(time=time, batch=batch), self.assertRaises(ValueError):
                c.advance(time, batch)
            self.assertEqual(c.next_due(), 10)
        self.assertEqual(c.advance(11)[0]["at"], 10)

    def test_ordered_prefix_has_no_future_withdrawal_or_wording(self):
        rows = [notice(text="first"), notice(15, closed=15, text="later")]
        c = ReviewClock()
        original = deepcopy(rows)
        c.advance(5, rows[:1])
        rows[0]["end"] = 900
        prefix = c.advance(10)
        self.assertEqual(c.next_due(), 20)
        self.assertEqual(c.advance(15, rows[1:])[0]["task"], "read")
        self.assertEqual(c.advance(21), [])
        other = ReviewClock()
        other.advance(5, original[:1])
        self.assertEqual(other.advance(10), prefix)
        self.assertEqual(other.advance(21)[0]["at"], 20)

    def test_stream_and_invalid_records_do_not_echo_the_draft(self):
        out = []
        sample = json.dumps(dict(at=5, notices=[notice(text="do not display")]))
        process(StringIO(sample + '\n{"at":25}\n'), out.append)
        self.assertEqual(len(json.loads(out[1])["events"]), 2)
        self.assertNotIn("do not display", str(out))
        for bad in ['{"at":1,"at":2}', '[]', '{"at":2,"notices":{}}',
                    '{"at":2,"notices":[{"extra":42}]}', '{"at":5.5}', 'invalid']:
            with self.assertRaisesRegex(ValueError, "line 2"):
                process([sample, bad], lambda s: None)


class ClockAuditTests(TestCase):
    def test_correct_totals_with_all_six_periods_and_example(self):
        counts = audit.verified()
        self.assertEqual((counts["publications"], counts["tasks"], counts["clock"]), (31737, 32622, 885))
        self.assertEqual((counts["starts"], counts["ends"], counts["affected"]), (227, 658, 707))
        self.assertEqual((counts["fixed"], counts["tied"], counts["stale"]), (1258, 15, 358))
        self.assertEqual(counts["quiet60"], 581)
        self.assertEqual(audit.maverick()["delay"], 11491)
        ElementTree.fromstring(audit.graphic())

    def test_same_second_ties_and_cutoff(self):
        raw = {"rows": {"a": [[1, None, 2, 6, "71", 1, 1], [6, 6, None, None, "71", 1, 1]],
                        "b": [[3, None, 7, 11, "72", 1, 1]], "c": [[8, None, 10, 11, "73", 1, 1]]},
               "excluded": []}
        counts = audit.measure(raw, 0, 10)["counts"]
        self.assertEqual((counts["clock"], counts["fixed"], counts["tied"], counts["stale"]), (2, 3, 1, 0))
        self.assertEqual((counts["changed5"], counts["censored5"], counts["quiet5"]), (1, 1, 0))

    def test_strict_gap_and_censoring(self):
        self.assertEqual(audit.window(10, 310, 320, 5), "changed")
        self.assertEqual(audit.window(10, 311, 320, 5), "quiet")
        self.assertEqual(audit.window(10, None, 310, 5), "censored")
        self.assertEqual(audit.window(10, None, 311, 5), "quiet")

    def test_reference_detects_missed_extra_and_changed_work(self):
        example = {"a": [[1, None, 2, 5, "71", 1, 1]]}
        expected = audit.reference(example, 0, 10)
        for actual in ({}, {**expected, ("a", 9): {}},
                       {k: dict(v, task="log") for k, v in expected.items()}):
            with self.assertRaises(ValueError):
                audit.compare(actual, expected)
