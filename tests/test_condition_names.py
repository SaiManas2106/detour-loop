from unittest import TestCase

from condition_review import challenge, condition_text, review
from semantic_review import evaluate


class ConditionNames(TestCase):
    def test_acronym_in_mixed_prose_and_place_name_are_unknown(self):
        for name in ("COACH", "Rail Authority", "Tram Street", "Ferry Plaza", "Express Transit"):
            q = "Where can I buy " + name + " passes?"
            text = "Passes can be bought on board the bus."
            rival = "The complaint desk opens tomorrow."
            self.assertEqual(challenge(q, text, rival, (4, 4), (-2, -2)), (False, False))
            self.assertEqual(challenge(q, rival, text, (-2, -2), (4, 4)), (True, True))

    def test_actual_modes_and_full_uppercase_signs_remain_distinct(self):
        for question in ("Which ferry should I board?", "WHICH FERRY SHOULD I BOARD?"):
            self.assertEqual(challenge(question, "Take the tram.", "Board the ferry.", (2,1), (2,1)), (False, True))
        self.assertEqual(condition_text("RAIL’s bus boards at Ferry Street."), "_’s bus boards at _ Street.")

    def test_no_change_to_selected_text_or_detail_check(self):
        question = "What is the price for a TRAM ticket?"
        lines = {"x": "The TRAM ticket office opens on Sundays.", "y": "Buy a ticket on the bus."}
        prior = evaluate(question, lines, ["x"], {"x": (-3, -2), "y": (3, 5)})
        result = review(question, lines, prior)
        self.assertEqual(result.visible, prior.visible)
        self.assertTrue(result.original.missing)
        self.assertIsNone(result.compare)
        self.assertIn("TRAM", lines["x"])
