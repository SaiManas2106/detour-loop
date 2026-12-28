"""Verify the frozen 2023 result and its separation from earlier archive examples."""

import json
import unittest
from unittest.mock import patch

from tools import confirm


class ConfirmationTests(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads((confirm.DATA / "confirmation.json").read_text(encoding="utf-8"))
        self.prior = confirm.prior_ids()

    def test_first_score_remains_reproducible_including_miss(self):
        report = confirm.verify()
        self.assertEqual(report["separation"]["alert_ids"], 64)
        self.assertEqual(report["separation"]["overlap"], [])
        self.assertEqual(report["links"], 25)
        self.assertEqual(report["metrics"]["review"]["disagreements"],
                         [{"id": "Y23-24", "extra": [], "missed": [("756", "757")]}])
        self.assertEqual(report["metrics"]["watch"]["fn"], 6)
        self.assertEqual(report["bounded"]["tp"], 6)
        self.assertFalse(report["bounded"]["disagreements"])

    def test_header_regression_is_separate_from_frozen_measurement(self):
        fixed = confirm.measure(use_headers=True)
        pair = next(d for d in fixed["details"] if d["id"] == "Y23-24")
        self.assertIn(("756", "757"), pair["possible"])
        self.assertFalse(pair["bounded"])
        self.assertFalse(pair["watch"])
        self.assertEqual(confirm.digest(confirm.TARGET), confirm.FIRST)

    def test_old_alert_ids_rejected_for_each_comparison_group(self):
        fresh = self.cases[0]["rows"][0]["id"]
        for group in self.prior:
            with self.subTest(group=group), self.assertRaisesRegex(ValueError, "fresh alert IDs"):
                confirm.validate(self.cases, {**self.prior, group: self.prior[group] | {fresh}})

    def test_repeated_case_alerts_rejected(self):
        self.cases[1]["rows"] = self.cases[0]["rows"]
        with self.assertRaisesRegex(ValueError, "fresh alert IDs"):
            confirm.validate(self.cases, self.prior)

    def test_future_revision_or_later_withdrawal_rejected(self):
        for field in ("modified", "closed"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "future evidence"):
                case = self.cases[0]
                with patch.dict(case["rows"][0], {field: case["at"] + 1}):
                    confirm.validate(self.cases, self.prior)

    def test_mutated_score_does_not_run_predictions(self):
        with patch.object(confirm, "digest", return_value="changed"), \
             patch.object(confirm, "measure") as score:
            with self.assertRaisesRegex(ValueError, "measurement changed"):
                confirm.verify()
            score.assert_not_called()
