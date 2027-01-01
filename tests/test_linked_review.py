import unittest

from linked_review import Request, boundary, canonical, compare, conflict, expand, requests, supported_form


class LinkedTests(unittest.TestCase):
    def test_follow_up_uses_words_from_question_only(self):
        pair = requests("Where do I collect my day pass? How much does it cost?")
        self.assertEqual(len(pair), 2)
        self.assertEqual(pair[1].subject, "day pass")
        self.assertEqual(pair[1].variant, "How much does the day pass cost?")
        self.assertTrue(expand("How much does it cost?", "Can I book a seat or a cabin?").unresolved)
        self.assertTrue(expand("What is its cost?", "Can I take my bike on a bus?").unresolved)
        self.assertTrue(expand("Where is that ramp?", "Is a lift available?").unresolved)

    def test_no_answer_borrowing(self):
        request = expand("Is it valid?", "Where do I buy a weekly pass?")
        lines = {"x": "The terminal closes early.", "y": "Space is limited."}
        result = compare(request, lines, dict.fromkeys(lines, 0), {"x": 4, "y": 1})
        self.assertIsNone(result.proposed)
        self.assertEqual(result.reason, "check_subject")

    def test_negation_and_bounds(self):
        self.assertIn("not allowed", canonical("Are bicycles prohibited on the 7 pm train?"))
        self.assertIn("7 pm", canonical("Are bicycles prohibited on the 7 pm train?"))
        self.assertFalse(conflict(expand("How far ahead should I book?"), "Book at least 3 days ahead."))
        self.assertEqual(conflict(expand("How far is it?"), "15 minutes by car."), "duration_only")
        self.assertEqual(boundary("At 20:00?", "Every 30 minutes until 7 pm."), "past_cutoff")
        self.assertFalse(boundary("At 00:30?", "Hourly from 11 pm until 1 am."))

    def test_validate_one_source_against_the_actual_detail(self):
        r = expand("How frequently does the harbor shuttle run at 8 pm?")
        lines = {"l": "The harbor shuttle runs hourly until 7 pm.",
                 "r": "From 7 pm until midnight the harbor shuttle runs twice an hour."}
        vals = {"l": 4, "r": 0}
        self.assertEqual(compare(r, lines, vals, vals).proposed, "r")
        self.assertFalse(supported_form(r, "From 7 pm until midnight a different vehicle runs hourly."))
        self.assertIsNone(compare(r, {"l": lines["l"]}, {"l": 4}, {"l": 4}).proposed)

    def test_ambiguity_and_bad_inputs(self):
        r = Request("Are they allowed?", "Are they allowed?", unresolved=True)
        self.assertFalse(compare(r, {"b": "Yes."}, {"b": 0}, {"b": 3}).proposed)
        with self.assertRaises(ValueError):
            compare(r, {"b": "Yes."}, {}, {})
        with self.assertRaises(ValueError):
            compare(r, {"b": "Yes."}, {"b": 0}, {"b": float("nan")})
        self.assertFalse(requests("Can I bring a bag and a coat?")[0].subject)
