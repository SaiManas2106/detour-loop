import unittest

import status_reader as reader
from notice_demo import inspect
from tools.read_outage import read


class StatusChecks(unittest.TestCase):
    def test_outage_and_description_do_not_supply_a_number(self):
        for preposition in ("from Oak Ave. to the lobby","near Gate 3","serving bays 3 and 4"):
            text=f"🚊 Elevator 011, {preposition}, is out of service. Use the other lift."
            result=inspect(text,lift_ids="011")
            self.assertEqual(result["suggested"],[])
            self.assertEqual(result["copied"]["status"],"check")
            self.assertEqual(result["copied"]["affected"],["011"])
            self.assertTrue(result["copied"]["hold"])
            mark=next(m for m in result["marks"] if m["role"]=="affected")
            self.assertEqual(text[slice(*mark["span"])],"011")
            # No assertion that an empty or unrelated list is safe.
            self.assertEqual(inspect(text,lift_ids="")["copied"]["status"],"manual")
            self.assertEqual(inspect(text,lift_ids="19")["copied"]["status"],"manual")

    def test_affected_id_can_also_be_recommended(self):
        text="Lift 78, from Bay Rd. to street level, is closed. Use lift 78."
        r=inspect(text,lift_ids="78")
        self.assertEqual(r["suggested"],["78"])
        self.assertEqual(r["conflicts"],["78"])
        self.assertEqual(r["copied"]["status"],"same")
        self.assertTrue(r["copied"]["hold"])
        self.assertEqual([(i["role"],i["span"][0]) for i in r["marks"]],
                         [("affected",text.index("78")),("suggested",text.rindex("78"))])

    def test_noise_keeps_original_offsets_and_prohibitions(self):
        text="🚇 Do not use liftÂ\xa091. Please use ElevatorÂ\xa042."
        r=read(text,"copy")
        self.assertEqual(r["recommended_ids"],["42"])
        self.assertEqual(len(r["spacing_repaired"]),2)
        self.assertEqual(r["source_spans"]["42"],[[text.index("42"),len(text)-1]])
        self.assertEqual(r["warnings"][0]["id"],"91")
        self.assertEqual(reader.view("Ângela 37"),"Ângela 37")

    def test_no_attachment_across_other_clauses(self):
        for t in ("If lift 52 is closed, wait for staff.",
                  "Use lift 52, from Gate A. Another entrance, is closed.",
                  "Lift 52, near lift 31, is closed.",
                  "Lift 52 is not closed.", "Lift 52 to track 9. Use the ramp."):
            with self.subTest(t=t):
                self.assertNotIn("52",inspect(t)["affected"])
        x=inspect("Use elevator 86, from North St. to the lobby, while lift 8 is closed.")
        self.assertEqual(x["suggested"],["86"])
        self.assertEqual(x["affected"],["8"])

    def test_nested_location_and_leading_zero(self):
        r=inspect("Elevator 07 (Track 2 (north) to lobby) unavailable. Use lift 7.",lift_ids="07")
        self.assertEqual(r["copied"]["missing"],["7"])
        self.assertEqual(r["copied"]["affected"],["07"])
        self.assertTrue(r["copied"]["hold"])

class ArchivedDrafts(unittest.TestCase):
    def test_before_retest_and_confirmation_stay_separate(self):
        from tools import status_audit as study
        results=study.summary(study.audit.read("swap-status"))
        self.assertEqual(results["initial"]["before"]["correct"],14)
        self.assertEqual(results["initial"]["after"]["correct"],15)
        self.assertEqual(results["initial"]["after"]["decisions"],
                         dict(caught=17,retained=8,deferred_original=9))
        self.assertEqual(results["confirmation_combined"]["after"]["correct"],2)
        self.assertEqual(results["confirmation_combined_strict"]["after"]["correct"],1)
        self.assertEqual(results["confirmation_combined_strict"]["n"],3)

    def test_counts_include_deferred_and_unchanged_controls(self):
        from tools import swap_scale as study
        import json
        scale=json.loads(study.RESULT.read_bytes())
        paired=json.loads(study.CONTROL.read_bytes())
        study.verify(scale)
        study.verify_control(paired,scale)
        self.assertEqual(scale["all"]["before"]["manual"],1252)
        self.assertEqual(scale["all"]["after"],{"hold":6122})
        self.assertEqual(paired["all"]["after"]["unchanged"],{"same":1005})
        self.assertEqual(paired["first_body"]["n"],44)
        paired["all"]["after"]["unchanged"]["same"]-=1
        with self.assertRaises(ValueError):
            study.verify_control(paired,scale)
