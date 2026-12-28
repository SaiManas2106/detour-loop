import unittest

from tools import copy_audit as audit
from notice_demo import inspect


class Decisions(unittest.TestCase):
    def test_exact_decisions_and_wrong_number_copied(self):
        r=dict(expected=["08"],printed=["7","08"],readings={m:["08"] for m in audit.VERSIONS})
        r["drafts"]=audit.variants(r["expected"],r["printed"])
        self.assertEqual(["7"],r["drafts"]["substituted"])
        self.assertEqual([],r["drafts"]["omitted"])
        tally=audit.stats([r])["decisions"]
        self.assertEqual(tally["current"]["correct"],4)
        self.assertEqual(tally["any_number"]["missed"],2)
        self.assertEqual(tally["flag_all"]["false_flag"],1)

    def test_undecided_is_not_correct(self):
        r=dict(expected=["41"],printed=["41"],readings={m:[] for m in audit.VERSIONS})
        r["drafts"]=audit.variants(r["expected"],r["printed"])
        tally=audit.stats([r])["decisions"]["current"]
        self.assertEqual(tally["manual"],3)
        self.assertEqual(tally.get("correct",0),0)

    def test_hold_even_when_the_lists_match(self):
        r=inspect("Affected equipment: Lift 45\nDetour: Use lift 45.",lift_ids="45")
        self.assertEqual("same",r["copied"]["status"])
        self.assertTrue(r["copied"]["hold"])
        self.assertEqual(["45"],r["conflicts"])

    def test_a_lead_is_not_a_recommendation(self):
        r=inspect("Lift 24 to platform 6. Arrive at platform 6 and use the lift.",lift_ids="24")
        self.assertEqual("manual",r["copied"]["status"])
        self.assertEqual([],r["suggested"])
        self.assertEqual(["24"],[v["id"] for v in r["tracks"]])

    def test_empty_list_means_every_number_was_removed(self):
        r=inspect("Lift 07 is closed. Use lift 04.",lift_ids="")
        self.assertEqual(["04"],r["copied"]["missing"])
        self.assertIsNone(inspect("Use lift 04.")["copied"])
