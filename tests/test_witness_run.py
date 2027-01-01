import json
import unittest
from unittest.mock import patch

from tools import witness_retrieval as search, witness_eval as trial, witness_review as demo


class WitnessRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table, cls.labels, _ = search.audit()

    def test_same_two_slot_budget_and_misses(self):
        for channel, expected in {
                "meaning": (8, 14, 34, 5), "text": (3, 6, 23, 4),
                "combined": (6, 10, 29, 5), "lexical": (3, 6, 21, 5)}.items():
            stats = search.tally(self.table, self.labels, channel)
            self.assertEqual(tuple(stats[k] for k in ("whole", "split", "facts", "unsupported")), expected)
        self.assertEqual(search.tally(self.table, self.labels, "meaning")["missing"], ["W10.1"])
        self.assertEqual(search.tally(self.table, self.labels, "meaning")["lost"], [])
        self.assertEqual(search.tally(self.table, self.labels, "combined")["lost"], ["W05", "W19"])

    def test_duplicate_winner_and_missing_answer(self):
        data = {"p": {"a": ["x", "z"]}, "p.1": {"a": ["x"]}, "p.2": {"a": ["x"]}}
        result = search.tally(data, {"p": {"facts": ["x", None]}}, "a")
        self.assertEqual((result["whole"], result["split"], result["facts"], result["unsupported"]),
                         (0, 0, 1, 1))

    def test_stale_inputs_and_incomplete_selection(self):
        answers = trial.panel.stations()
        signals = json.loads(trial.STATION.read_bytes())
        q, ts = answers["W01.1"]
        with self.assertRaisesRegex(ValueError, "changed"):
            trial.evaluate(q, list(reversed(ts)), signals["W01.1"], [0, 1])
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            trial.decisions(answers, signals, {})

    def test_actual_line_filtered_even_if_outside_first_two(self):
        cases = trial.station_cases(self.table, self.labels)
        self.assertEqual(cases["W10.1"]["withdrawn"], [0, 1])
        self.assertNotIn("withdrawn", cases["W04.2"])
        for parent, key in self.labels.items():
            for n, wanted in enumerate(key["facts"], 1):
                if not wanted:
                    continue
                part = f"{parent}.{n}"
                order = self.table[part]["meaning"]
                self.assertEqual([order[j] for j in cases[part]["withdrawn"]],
                                 [line for line in order if line != wanted][:2])

    def test_no_credit_for_deferring_or_for_retrieval_miss(self):
        pair = trial.judge({"actions": [[None, "ask", ""], [None, "abstain", ""]]},
                           [0, 1], set(), {-1}, True, False)
        self.assertEqual((pair[0]["found"], pair[1]["answerable"], pair[1]["implied"]), (0, 1, 1))
        self.assertFalse(any(trial.gate(pair)[k] for k in ("precision", "requests")))
        with self.assertRaisesRegex(ValueError, "withdrawn"):
            trial.judge({"actions": [[2, "inspect", ""], [1, "inspect", ""]]},
                        [0, 1], set(), set(), False, True)

    def test_rejected_override_is_invisible_to_default_reader(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from passage_support import Decision
        from sentence_witness import Witness
        out = StringIO()
        with patch.object(demo, "compare", return_value=(Decision("abstain"), Decision("inspect", "bad"),
                                                         {"bad": Witness("implied_rule", (0, 3))})):
            with redirect_stdout(out):
                demo.inspect("Always?", {"bad": "Sometimes"}, (), {})
        self.assertIn("abstain", out.getvalue())
        self.assertNotIn("bad", out.getvalue())

    def test_withdrawal_is_a_separate_editor_action(self):
        out = []
        with patch("pinecone_gateway._request", side_effect=AssertionError):
            demo.example("W07", "marsh07", out.append)
        self.assertIn("Already cited / marsh08", out)
        self.assertTrue(out[-1].endswith("W07.1"))
        self.assertNotIn("Inspect marsh07", "\n".join(out).split("Exercise only.")[-1])
