import unittest
from unittest.mock import patch

from passage_support import Decision
from sentence_witness import locate, compare


class WitnessTests(unittest.TestCase):
    def test_fragment_indexes_are_for_original_text(self):
        text = "Fare policy.   Audio commentary is delivered in Spanish."
        w = locate("Is there a commentary?", text)
        self.assertEqual(w.kind, "implied_use")
        self.assertEqual(text[slice(*w.span)], "Audio commentary is delivered in Spanish.")

    def test_time_and_payment(self):
        self.assertEqual(locate("How often does it run?", "The boat runs in wet weather.").kind, "missing_value")
        self.assertNotEqual(locate("When can I park?", "Parking is prohibited.").kind, "missing_value")
        self.assertEqual(locate("Can we buy food?", "You may bring your own food.").kind, "missing_property")

    def test_availability_inferred_only_from_same_topic(self):
        lines = {"a": "The narration is delivered by local guides.", "b": "The bar serves tea."}
        signals = (dict.fromkeys(lines, (-1, -1)), dict.fromkeys(lines, -1), dict.fromkeys(lines, -1),
                   {"a": .71, "b": .43})
        old = Decision("ask")
        with patch("sentence_witness.baseline", return_value=(old, old)):
            for q, expected in (("Is commentary provided?", "a"), ("Is there tea without milk?", None),
                                ("Is there a nursery?", None)):
                _, revised, _ = compare(q, lines, signals, dict.fromkeys(lines, "unrelated"))
                self.assertEqual(revised.line, expected)

    def test_two_equal_supports_cannot_break_a_tie(self):
        lines = dict.fromkeys(("x", "y"), "The bus runs every day.")
        signals = (dict.fromkeys(lines, (1, 1)), *(dict.fromkeys(lines, .9) for _ in range(3)))
        old = Decision("abstain")
        with patch("sentence_witness.baseline", return_value=(old, old)):
            after = compare("Is there a bus?", lines, signals, dict.fromkeys(lines, "partial"))[1]
        self.assertEqual(after, old)
