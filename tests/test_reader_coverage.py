import json
import unittest

from tools import reader_coverage as audit


class CandidateTest(unittest.TestCase):
    def test_correct_via_other_reader_is_never_an_extraction_miss(self):
        out = audit.partition(["1", "2", "3"], ["1", "4"], ["2", "4"])
        self.assertEqual(out["correct_outside"], 1)
        self.assertEqual(out["missed_no_candidate"], 1)
        self.assertEqual(out["missed_with_candidate"], 1)
        self.assertEqual(out["extra"], 1)

    def test_reference_roles_do_not_come_from_candidates(self):
        out = audit.partition([], [], ["3"])
        self.assertEqual(out["correct"], 0)
        self.assertEqual(out["extra"], 0)
        self.assertEqual(out["expected"], 0)

    def test_reject_missing_duplicate_or_unknown_evidence(self):
        observed = json.loads(audit.RESULT.read_bytes())
        key = next(iter(observed))
        for bad in (observed | {key: ["5", "5"]}, observed | {"new": []}, {}):
            with self.assertRaises(ValueError):
                audit.summary(bad)

    def test_complete_recount_with_separate_cohorts(self):
        report = audit.summary(json.loads(audit.RESULT.read_bytes()))
        self.assertEqual(sum(r["notices"] for r in report.values()), 205)
        self.assertEqual(report["Valencia / new operators"]["notices"], 3)
        self.assertEqual(report["Genoa sections"]["correct"], 2)
        self.assertEqual(report["Buenos Aires station boards"]["notices"], 13)
        self.assertEqual(report["street / new operators"]["notices"], 1)
        self.assertEqual(report["street / other direct"]["notices"], 2)
        self.assertEqual(report["municipal / other direct"]["missed_no_candidate"], 2)
        self.assertEqual(report["second / other direct"]["missed_with_candidate"], 2)
        self.assertEqual(report["retest / indexed"]["missed_with_candidate"], 1)
        self.assertEqual(report["second / new operators"]["expected"], 0)
        self.assertEqual(report["Boston"]["correct_outside"], 3)
        for out in report.values():
            self.assertEqual(out["expected"], out["correct"] + out["missed_with_candidate"]
                             + out["missed_no_candidate"])
