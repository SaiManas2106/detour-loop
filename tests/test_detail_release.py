from unittest import TestCase
import json

from tools import citation_desk as desk, detail_eval as study, review_question as editor
from tools.condition_eval import target


class DetailReleaseTest(TestCase):
    def setUp(self):
        self.demo = editor.locked("detail-demo", editor.DETAIL_DEMO)

    def test_decisions_on_all_fictional_selections(self):
        for case, (q, _) in self.demo["questions"].items():
            for line in self.demo["lines"]:
                args = q, self.demo["lines"], [line], self.demo["scores"][case]
                result = editor.decision(*args, intent=True)
                self.assertEqual(result["selected"], (line,))
                self.assertTrue(result["manual_review_required"])
                self.assertTrue(result["requested"])
                self.assertEqual(bool(result["missing"]),
                                 (case, line) not in (("locate", "directory"), ("redeem", "checkout")))
                self.assertNotIn(q, str(result))
                self.assertTrue(all(t not in str(result) for t in self.demo["lines"].values()))
                compared = editor.decision(*args, fares=True)
                experiment = compared.pop("fare_trial")
                self.assertEqual(compared, result)
                self.assertEqual(experiment["editor_prompt"], editor.intent_view(*args)[0].paired)

    def test_desk_distinguishes_two_actions_even_on_wrong_passages(self):
        from unittest.mock import Mock
        for case, wrong, hint in (("locate", "checkout", "where the code appears"),
                                  ("redeem", "directory", "how to apply the code")):
            model = Mock()
            model.scores.return_value = self.demo["scores"][case]
            q, right = self.demo["questions"][case]
            output = []
            check, _ = desk.present(model, q, self.demo["lines"], [wrong], output.append, intent=True)
            self.assertEqual(check.action, "ask")
            self.assertTrue(any(hint in s for s in output))
            self.assertFalse(any("No matching detail for price" in s for s in output))
            self.assertTrue(any(right in s for s in output))
            check, _ = desk.present(model, q, self.demo["lines"], [right], output.append, intent=True)
            self.assertEqual(check.action, "review")

    def test_history_and_current_prompt_are_separate(self):
        d = editor.locked("fare-demo", editor.FARE_DEMO)
        q, selected = d["questions"]["inclusion"]
        view = editor.decision(q, d["lines"], [selected], d["scores"]["inclusion"], fares=True)
        self.assertTrue(view["fare_trial"]["prior_prompt"])
        self.assertFalse(view["fare_trial"]["editor_prompt"])
        self.assertFalse(view["missing"])

    def test_missing_answer_challenge_detects_loss_in_rank_only_variant(self):
        pages, key = study.locked()
        rows = json.loads(study.RECORD.read_bytes())
        groups, sides, _, _ = study.grade(rows, pages, key)
        weaker, control, changes, _ = study.grade(rows, pages, key, method=1)
        self.assertEqual((groups["focus"]["hits"], groups["focus"]["false"]), (33, 8))
        self.assertLess(weaker["focus"]["false"], groups["focus"]["false"])
        self.assertEqual(sides["neither"]["I"], 162)
        self.assertEqual((control["neither"]["lost"], sides["neither"]["lost"]), (1, 0))
        self.assertIn(("hopper", 4, "rivals", 3, "lost"), changes)
        self.assertTrue(study.release(groups, sides))
        self.assertFalse(study.release(weaker, control))
        self.assertFalse(target(groups["focus"]))

    def test_fail_closed_on_drift(self):
        pages, key = study.locked()
        rows = json.loads(study.RECORD.read_bytes())
        rows["sea"][0]["rivals"][0] = [False, 1, True]
        with self.assertRaises((ValueError, AssertionError, RuntimeError)):
            study.grade(rows, pages, key)
