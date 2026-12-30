import copy
import contextlib
import io
import json
import unittest

from tools import transit_cabins as trial


class CabinTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = trial.locked()
        cls.results = json.loads(trial.RESULTS.read_bytes())

    def test_same_operator_two_templates_and_one_positive_event(self):
        self.assertEqual(len({r["agency"] for r in self.rows}), 1)
        self.assertEqual(len({r["pattern"] for r in self.rows}), 2)
        self.assertEqual([r["expected"] for r in self.rows], [["3", "4"], []])
        for row in self.rows:
            self.assertEqual(row["group"], "municipal-operator-outage")
            self.assertNotEqual(trial.field.group(row), "new operators")

    def test_misses_are_counted_even_if_no_identifiers_were_predicted(self):
        with contextlib.redirect_stdout(io.StringIO()):
            stats = trial.verify(self.rows, self.results)
        for version in trial.frozen.VERSIONS:
            self.assertEqual(stats["passenger"][version + "_missed"], 2)
            self.assertEqual(stats["passenger"][version + "_correct"], 0)
            self.assertEqual(stats["affected"][version + "_missed"], 4)
        self.assertEqual(trial.field.decision(stats["passenger"]), "insufficient evidence")
        self.assertEqual(trial.field.ratio(0, 0), "undefined")
        self.assertEqual(trial.field.ratio(0, 2), "0.00%")

    def test_wrong_body_fails_before_inference(self):
        with self.assertRaisesRegex(ValueError, "source changed"):
            trial.replay(self.rows, [dict(id=r["id"], text="different") for r in self.rows])

    def test_reject_swapped_source_and_duplicate_predictions(self):
        broken = copy.deepcopy(self.results)
        pair, control = broken.values()
        pair["digest"] = control["digest"]
        with self.assertRaises(ValueError):
            trial.verify(self.rows, broken)
        broken = copy.deepcopy(self.results)
        broken["lacerda22"]["readings"]["current"]["passenger"] = ["3", "3"]
        with self.assertRaises(ValueError):
            trial.verify(self.rows, broken)
