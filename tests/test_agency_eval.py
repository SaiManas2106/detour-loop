"""Prevent label leakage, lost references and misleading rates in the real study."""
import unittest

from tools import agency_eval as study
from tools import overlap, full_notices
from language import RX


class AgencyEvidence(unittest.TestCase):
    def test_pasted_notice_scope_and_overlap(self):
        trial=full_notices.evaluate("real-whole",RX)
        group=trial["summary"]
        self.assertEqual((group["cases"],group["controls"],group["links"]),(57,46,16))
        self.assertEqual(group["metrics"]["prior"]["failed_ids"],["657362","674614"])
        self.assertEqual(group["metrics"]["reader"]["failed_ids"],[])
        self.assertEqual(group["lost"],[])
        for key,ids in overlap.groups().items():
            subset=study.report([d for d in trial["details"] if d["id"] in ids])
            self.assertEqual((subset["cases"],subset["links"]),
                (22,4) if key=="no_repeated_sentence" else (3,1))
            self.assertEqual(subset["metrics"]["prior"],subset["metrics"]["reader"])

    def test_network_failure_stays_visible(self):
        first=full_notices.evaluate("real-network",full_notices.FIFTH)["summary"]
        self.assertFalse(first["meets_point_targets"])
        self.assertEqual(first["metrics"]["reader"]["failed_ids"],["652952"])
        later=full_notices.evaluate("real-network",RX)["summary"]
        self.assertEqual(later["lost"],[])
        self.assertEqual(later["metrics"]["reader"]["exact"],12)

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
