import unittest

from answer_form import guard, implication, evaluate
from evidence_scope import normal


class AnswerFormTests(unittest.TestCase):
    def test_equivalent_terms_and_rule(self):
        for question, passage, expected in [
            ("Can we bring a stroller?", "Only folded pushchairs are accepted on board.", "carriage_policy"),
            ("Do you have restrooms?", "The coach is equipped with a toilet.", "facility_policy"),
            ("Can I take my bike?", "Bicycles are prohibited.", "carriage_policy"),
            ("Can we purchase drinks?", "Beverages are sold on board.", "sale_policy"),
            ("Are reservations required?", "You may buy tickets at the pier.", "alternative_transaction")
        ]:
            with self.subTest(q=question):
                self.assertEqual(implication(normal(question), normal(passage)), expected)

    def test_qualifiers_are_not_interchangeable(self):
        for question, passage in [
            ("Can I take an electric bike?", "Bicycles allowed."),
            ("Can I bring a stroller?", "Contact us to ask whether pushchairs are permitted."),
            ("Can I rent a stroller?", "Pushchairs are allowed."),
            ("Can I bring dogs?", "Hot dogs are permitted."),
            ("Do you sell food?", "You can bring your own snacks."),
            ("Is there a restroom on board?", "There is a toilet at the station."),
            ("Do I need a reservation for a group?", "You may buy tickets at the pier."),
            ("Do you offer free Wi-Fi?", "Internet access is available."),
            ("Can I carry a bike?", "A bicycle rental deposit must be paid.")
        ]:
            with self.subTest(q=question):
                self.assertIsNone(implication(normal(question), normal(passage)))

    def test_no_invented_answer_or_silent_switch_to_a_runner_up(self):
        q = "Can we bring a stroller?"
        lines = {"a": "Folded pushchairs are permitted.", "b": "Strollers are prohibited."}
        def decide():
            return evaluate(q, lines, {k: (-3, -9) for k in lines}, dict.fromkeys(lines, -6),
                            dict.fromkeys(lines, -4), dict.fromkeys(lines, .5))
        self.assertIsNone(decide().line)
        lines["b"] = "Phones must be silent."
        self.assertEqual(decide().line, "a")
        lines["a"] = "The pushchair page was updated."
        self.assertIsNone(decide().line)

    def test_form_is_not_a_keyword_match(self):
        for q, t, reason in [
            ("how many bicycles fit?", "multiple bikes fit.", "missing_number"),
            ("when and where do we board?", "boarding starts ten minutes early.", "missing_place"),
            ("what time does it leave?", "please call.", "missing_time"),
            ("do you have luggage storage?", "contact us to confirm availability.", "request_only"),
            ("do you sell drinks?", "bring your own beverages.", "carrying_is_not_sale"),
            ("is there an admission fee?", "please ask at the desk.", "missing_price"),
            ("do you have luggage storage?", "we have lockers. please call.", None)
        ]:
            with self.subTest(q=q):
                self.assertEqual(guard(q, t, 1, .75, .5), reason)
