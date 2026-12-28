"""Prevent label leakage, lost references and misleading rates in the real study."""
import unittest

from tools import agency_eval as study


class AgencyEvidence(unittest.TestCase):
    def test_denominators(self):
        empty=study.report([dict(id="empty",expected=[],reader=[],prior=[],literal=[])])
        self.assertIsNone(empty["meets_point_targets"])
        self.assertIsNone(empty["metrics"]["reader"]["precision_interval"])
        self.assertIsNone(empty["metrics"]["reader"]["recall"])

    def test_label_changes_do_not_change_predictions(self):
        for row in study.frozen("real-boston")+study.frozen("real-recent"):
            direct=study.score(row)
            mislabeled=study.score({"id":"dummy","text":row["text"],"lift":row["lift"],"expected":["99999"]})
            for key in ["reader","prior","literal","references"]:
                self.assertEqual(direct[key],mislabeled[key])

    def test_holdout_and_targets(self):
        report=study.evaluate()
        combined=report["groups"]["all"]
        self.assertEqual((combined["cases"],combined["links"],combined["controls"]),(215,173,93))
        self.assertEqual(combined["lost"],[])
        self.assertEqual(combined["metrics"]["reader"]["failed_ids"],["333512","336398"])
        self.assertTrue(combined["meets_point_targets"])
        self.assertEqual(report["groups"]["new_in_december"]["links"],1)

    def test_real_gate_fails_for_recall_loss_even_with_perfect_precision(self):
        rows=[dict(id=str(n),expected=["78"],reader=["78"] if n else [],
                   literal=["78"],prior=["78"]) for n in range(50)]
        stats=study.report(rows)
        self.assertEqual(stats["metrics"]["reader"]["precision"],1)
        self.assertFalse(stats["meets_point_targets"])
        self.assertEqual(stats["lost"],[["0",["78"]]])
