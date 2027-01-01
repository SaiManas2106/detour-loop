import io
import json
from unittest import TestCase

from tools import try_response as trial


class ComparisonTests(TestCase):
    def test_examples_are_real_advisories(self):
        for case, before, after in (
            ("print", True, False), ("arrival", True, False), ("window", True, True),
            ("adult", False, True), ("sunday", True, True)
        ):
            with self.subTest(case=case):
                q, lines, chosen, scores = trial.example(case)
                result = trial.compare(q, lines, chosen, scores)
                self.assertEqual((result["booking_warning"], result["response_warning"]), (before, after))
                self.assertEqual(tuple(chosen), result["selected"])
                self.assertEqual(result["booking"]["visible"], result["visible"])
                self.assertTrue(result["manual_review_required"])
                self.assertEqual(bool(result["finding"]), before != after)
                encoded = json.dumps(result)
                for text in [q, *lines.values()]:
                    self.assertNotIn(text, encoded)

    def test_private_input_does_not_change_default(self):
        q, lines, chosen, scores = trial.example("print")
        args = trial.editor.private(io.BytesIO(json.dumps(
            dict(question=q, lines=lines, selected=chosen)).encode("utf-8")))
        before = trial.editor.decision(*args, scores, booking=True)
        self.assertEqual(trial.compare(*args, scores)["booking"], before)
        self.assertEqual(trial.editor.decision(*args, scores, booking=True), before)
        with self.assertRaises(ValueError):
            trial.compare(q, lines, ["missing"], scores)

    def test_coverage_can_only_add_condition_checks(self):
        from tools import citation_desk as desk
        from unittest.mock import Mock
        for case in trial.CASES:
            q, lines, chosen, scores = trial.example(case)
            args = q, lines, chosen, scores
            original = trial.editor.decision(*args, booking=True)
            released = trial.editor.decision(*args, coverage=True)
            if case == "adult":
                self.assertEqual(released["missing"], ("a condition covering children",))
                self.assertFalse(original["missing"])
            else:
                self.assertEqual(original, released)
            model = Mock()
            model.scores.return_value = scores
            prompts = []
            check, _ = desk.present(model, q, lines, chosen, prompts.append, coverage=True)
            self.assertEqual(released["missing"], check.missing)
            self.assertEqual(released["outside"], check.outside)
            self.assertTrue(released["manual_review_required"])
            if case == "adult":
                self.assertIn("a condition covering children", " ".join(prompts))
        with self.assertRaises(ValueError):
            trial.editor.decision(*args, coverage=True, fares=True)

    def test_never_suppress_on_a_multi_selection(self):
        q, lines, _, scores = trial.example("arrival")
        outcome = trial.compare(q, lines, list(lines), scores)
        self.assertEqual(outcome["booking_warning"], outcome["response_warning"])
        self.assertIsNone(outcome["finding"])
