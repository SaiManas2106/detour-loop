from unittest import TestCase
import json

from tools import map_study as final
from tools import transit_study as initial


class TransitStudyTest(TestCase):
    def test_blind_denominator_is_independent_of_retest(self):
        data = json.loads(final.REPORT.read_bytes())
        before = final.sequence(data["fresh"])
        data["retest"][0]["map"] = ["fictional"]
        self.assertEqual(before, final.sequence(data["fresh"]))

    def test_replay_detects_changed_evidence(self):
        data = json.loads(final.REPORT.read_bytes())
        row = next(r for r in data["fresh"] if r["map"])
        row["evidence"][row["map"][0]] = [0, 0]
        with self.assertRaises(ValueError):
            final.validate(data)

    def test_no_positive_id_means_no_pass(self):
        sample = dict(agency="Transit", id="a", layout=[], transit=[], expected=[])
        score = initial.score([sample])["methods"]["transit"]
        self.assertFalse(score["passes"])
        self.assertIsNone(score["precision"])
        self.assertIsNone(score["recall"])

    def test_recall_requires_retaining_same_reference(self):
        sample = dict(agency="Transit", id="a", layout=["8"], transit=["7"], expected=["7", "8"])
        score = initial.score([sample])["methods"]["transit"]
        self.assertEqual(score["lost"], {"a": ["8"]})
        self.assertFalse(score["passes"])
