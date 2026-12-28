from unittest import TestCase
import json

from tools import outage_study as first
from tools import outage_followup as later


class StudyTests(TestCase):
    def test_records_are_separated_and_count_candidate_misses(self):
        report = json.loads((first.DATA / later.REPORT).read_bytes())
        later.validate(report)
        self.assertEqual(len(report["details"]), 61)
        self.assertEqual(sum(r["cohort"].startswith("retest_") for r in report["details"]), 42)
        stats = report["scores"]["new_campus"]["all"]
        self.assertEqual(stats["missed_candidates"], 4)
        self.assertEqual(stats["metrics"]["model"]["fn"], 12)
        self.assertFalse(stats["metrics"]["model"]["target_on_sample"])
        self.assertFalse(stats["metrics"]["trained"]["target_on_sample"])

    def test_never_turn_zero_predictions_into_perfect_precision(self):
        report = json.loads((first.DATA / "outage-first.json").read_bytes())
        first.verify(report, first.SOURCES)
        m = report["scores"]["transport"]["all"]["metrics"]["model"]
        self.assertIsNone(m["precision"])
        self.assertEqual(m["recall"], 0)
        self.assertFalse(m["target_on_sample"])

    def test_changed_votes_rejected_even_if_totals_unchanged(self):
        report = json.loads((first.DATA / later.REPORT).read_bytes())
        r = next(r for r in report["details"] if r["cohort"] == "new_airport" and r["additional"])
        r["additional"][next(iter(r["additional"]))] = "USE"
        with self.assertRaises(ValueError):
            later.validate(report)
