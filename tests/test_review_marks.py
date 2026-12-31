from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from tools import review_marks as marks


class ReviewMarkTests(TestCase):
    @classmethod
    def setUpClass(cls):
        trace = marks.desk.read("sprite-trace.json")
        _, cls.snapshots = marks.recovery.recording(trace)
        cls.result = marks.verify(trace)

    def test_comparison_counts_only_consecutive_transitions(self):
        rows = self.result["transitions"]
        self.assertEqual(len({(r["station"], r["step"]) for r in rows}), 15)
        self.assertEqual(self.result["stats"], dict(stations=5, changes=15, published=10, clocks=5,
                         moved=9, retained=1, same=3, persisted=20, rejected=30, undone=20))
        self.assertEqual([x["station"] for x in rows if x["cause"] == "clock"],
                         list(marks.desk.engine.CASES))
        self.assertEqual(marks.report(self.result), marks.REPORT.read_text(encoding="utf-8"))

    def test_publication_compares_every_source_field_independently_of_order(self):
        previous, current = self.snapshots[1:3]
        candidate = deepcopy(current)
        candidate["notices"].reverse()
        self.assertEqual(marks.transition(previous, candidate)["cause"], "clock")
        for field in ("text", "modified", "lift", "header", "end"):
            changed = deepcopy(candidate)
            changed["notices"][0][field] = "changed"
            self.assertEqual(marks.transition(previous, changed)["cause"], "publication")
        candidate["notices"].pop()
        self.assertEqual(marks.transition(previous, candidate)["cause"], "alert set")

    def test_do_not_count_an_arbitrary_timestamp_as_a_clock_change(self):
        previous, current = self.snapshots[1:3]
        for modified in (dict(at=previous["at"] + 1), dict(notices=previous["notices"]),
                         dict(station="another"), dict(version=previous["version"]),
                         dict(step=3), dict(drafts=[])):
            with self.assertRaises(ValueError):
                marks.transition(previous, dict(current, **modified))
        repeated = current["notices"] * 2
        with self.assertRaises(ValueError):
            marks.source(dict(current, notices=repeated))

    def test_accepting_an_old_save_breaks_verification(self):
        original = marks.desk.Desk.run

        def accept(runtime, station, step, decision=None, custom=None):
            if decision and decision["version"] == self.snapshots[0]["version"] and step == 1:
                return dict(checked=True)
            return original(runtime, station, step, decision=decision, custom=custom)

        with patch.object(marks.desk.Desk, "run", accept), self.assertRaisesRegex(ValueError, "older review"):
            marks.verify()
