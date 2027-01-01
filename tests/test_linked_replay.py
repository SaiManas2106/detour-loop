import unittest

from tools import linked_editor as editor
from tools import linked_eval as trial


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.batch = editor.practice()

    def test_withdraw_from_both_lists(self):
        actions = 0
        for question, parts in self.batch.values():
            before = [editor.decide(p) for p in parts]
            for k in {line for p in parts for line in p[1]}:
                actions += 1
                for p, baseline in zip(parts, before, strict=True):
                    decision = editor.decide(p, k)
                    self.assertNotIn(k, (decision.earlier, decision.proposed))
                    if k not in p[1]:
                        self.assertEqual(decision, baseline)
            self.assertEqual(before, [editor.decide(p) for p in parts])
        self.assertEqual(actions, 95)

    def test_station_and_cutoff(self):
        _, (dog, coach) = self.batch["W15"]
        self.assertEqual(editor.decide(dog, "pier11").proposed, "pier12")
        self.assertEqual(editor.decide(coach).proposed, "pier11")
        self.assertIsNone(editor.decide(coach, "pier11").proposed)
        _, (_, time) = self.batch["W10"]
        self.assertEqual(editor.decide(time).earlier, "canal09")
        self.assertEqual(editor.decide(time).proposed, "canal10")
        self.assertIsNone(editor.decide(time, "canal10").proposed)

    def test_show_ambiguity_and_reject_unknown_withdrawal(self):
        lines = []
        editor.present(*self.batch["W16"], emit=lines.append)
        self.assertTrue(any("Clarify" in line for line in lines))
        self.assertIn("No evidence approved", lines[-1])
        with self.assertRaises(ValueError):
            editor.present(*self.batch["W16"], withdraw="other", emit=lines.append)

    def test_manual_view_shows_every_remaining_line_without_changing_decision(self):
        lines = []
        editor.present(*self.batch["W15"], "pier11", lines.append, show_all=True)
        self.assertNotIn("pier11", "\n".join(lines[3:]))
        self.assertEqual(len([s for s in lines if s.startswith("  ")]), 5)
        self.assertTrue(any("Leave open" in line for line in lines))

    def test_local_reuses_only_identical_queries(self):
        calls = []
        def read(q, texts):
            calls.append((q, texts))
            return {}
        parts = editor.local("Where is my day pass? How much does it cost?", {"a": "Example"}, read)
        self.assertEqual(len(parts), 2)
        self.assertEqual([q for q, _ in calls], ["Where is my day pass?", "How much does it cost?",
                                                "How much does the day pass cost?"])
        self.assertTrue(all(ts == ["Example"] for _, ts in calls))


class MetricsTests(unittest.TestCase):
    def test_uncertainty_is_not_success_or_clear_gap(self):
        _, _, last = trial.count({"picks": [None, None, 1]}, ("IUI", set()), {0, 1})
        self.assertEqual((last["shown"], last["valid"], last["gaps"]), (1, 0, 0))

    def test_withdrawal_invalidates_a_pick(self):
        with self.assertRaises(ValueError):
            trial.count({"picks": [None, None, 2]}, ("IID", set()), {0, 1})

    def test_detect_lost_indirect_even_with_equal_recall(self):
        _, _, last = trial.count({"picks": [1, 1, 0]}, ("DDI", {1}), {0, 1})
        self.assertEqual((last["lost_valid"], last["lost_recognized"]), (0, 1))

    def test_unresolved_does_not_inherit_the_last_recorded_query(self):
        from tools.linked_transfer import audit_order
        from unittest.mock import patch
        req = trial.expand("Can I use it free of charge?", "Is a pass or a ticket required?")
        self.assertTrue(req.unresolved)
        self.assertEqual(req.original, req.variant)
        lines = ["A", "B", "C"]
        forms = [dict(raw={"chosen": [1, 0, 0]}), dict(raw={"chosen": [0, 1, 0]})]
        def mocked_order(q, texts, raw):
            return sorted(texts, key=lambda k: (-raw["chosen"][list(texts).index(k)], k))
        with patch("tools.linked_transfer.ordered", side_effect=mocked_order), \
                patch("tools.linked_transfer.trial.evaluate", return_value={"three": {"picks": [None]*3}}):
            result = audit_order(req, lines, {"forms": forms})
        self.assertEqual([o[0] for o in result["order"]], [0, 1, 0])

    def test_mismatched_form_stops_before_scoring(self):
        req = trial.expand("How frequently does the train run?")
        ts = ["One", "Two", "Three"]
        row = dict(input=trial.digest([req.original, ts]), forms=[{"query": trial.digest(req.original)}])
        with self.assertRaisesRegex(ValueError, "Changed question"):
            trial.evaluate(req, ts, row)
