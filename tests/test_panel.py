"""Fictional answer patterns only. Never reported as volunteers."""
from io import StringIO
import json
import unittest
from unittest.mock import patch

from tools import panel


class PanelTests(unittest.TestCase):
    def test_digest_fails_closed(self):
        self.assertEqual(len(panel.frozen()),6)
        with patch.object(panel.status_reader,"predict",return_value={"model":["INVALID"]}):
            with self.assertRaises(ValueError):
                panel.frozen()

    def test_views_silence_and_singletons_have_no_score(self):
        for codes,confirmed in (("",True),("DL1-000000-0",True),
                                 ("DL1-000000-0\nDL1-317373-1",False)):
            data=panel.compare(panel.counts(StringIO(codes)),confirmed=confirmed)
            self.assertIsNone(data["readers"])
            self.assertIsNone(data["agreement"])

    def test_identical_patterns_need_verified_distinct_people(self):
        counts=panel.counts(["DL1-000000-0"]*2)
        report=panel.compare(counts)
        self.assertIsNone(report["participants"])
        self.assertEqual(report["same_pattern_repeats"],1)
        checked=panel.compare(counts,confirmed=True)
        self.assertEqual(checked["participants"],2)
        self.assertEqual(checked["agreement"]["agreed"],6)
        self.assertIsNone(checked["readers"]["standalone"]["recall"])

    def test_compare_on_identical_subset_and_do_not_export_individual_choices(self):
        fake=["DL1-204030-9","DL1-304?30-6","DL1-?04030-6"]
        result=panel.compare(panel.counts(fake),confirmed=True)
        self.assertEqual(result["agreement"],dict(agreed=4,total=6,uncertain=2,disputed=0,
                                                  definite_answers=16,all_answers=18))
        self.assertEqual(result["readers"]["legacy"]["items"],4)
        self.assertLessEqual(result["readers"]["standalone"]["exact"],4)
        for marker in (*fake,"514165","choices","votes","notice"):
            self.assertNotIn(marker,json.dumps(result))

    def test_withhold_score_on_inconclusive_items(self):
        for other,kind in (("DL1-??????-9","uncertain"),("DL1-317373-1","disputed")):
            r=panel.compare(panel.counts(["DL1-000000-0",other]),confirmed=True)
            self.assertEqual(r["agreement"][kind],6)
            self.assertIsNone(r["readers"])

    def test_reject_messages_or_malformed_input_without_echo(self):
        with self.assertRaisesRegex(ValueError,"line 2") as e:
            panel.counts(["DL1-000000-0","private text"])
        self.assertNotIn("private text",str(e.exception))
