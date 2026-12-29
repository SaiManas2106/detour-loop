from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch
import os

from tools import confirm_sprite as check


class ConfirmationTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=check.project(check.desk.read("sprite-trace.json"))

    def test_comparison_requires_order_actions_and_current_policy(self):
        same=deepcopy(self.rows)
        for row in same:
            if not row["additional_review"]:
                del row["additional_review"]
        result=check.compare(self.rows,same)
        self.assertEqual(result["observations"],20)
        self.assertEqual(result["additional_checks"],2)
        self.assertEqual(result["retrieval"],dict(connected=11,cached=3,idle=6))
        for field in ("version","held","previous","additional_review","connector"):
            changed=deepcopy(same)
            changed[0][field]="invalid"
            with self.assertRaises(ValueError):
                check.compare(self.rows,changed)

    def test_missing_and_reordered_results(self):
        with self.assertRaises(ValueError):
            check.compare(self.rows,self.rows[1:])
        changed=deepcopy(self.rows)
        changed[0]["hits"].reverse()
        with self.assertRaises(ValueError):
            check.compare(self.rows,changed)

    @patch.object(check.gateway,"_probe",side_effect=AssertionError("unexpected gateway call"))
    def test_live_requires_explicit_mode(self,_):
        with patch.dict(os.environ,DETOUR_PINECONE="hybrid"):
            self.assertEqual(check.verify()["mode"],"offline")
        with patch.dict(os.environ,DETOUR_PINECONE=""):
            with self.assertRaises(ValueError):
                check.verify(True)
