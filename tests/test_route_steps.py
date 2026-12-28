from unittest import TestCase
from unittest.mock import patch

from language import references
import route_steps as route


class RouteTests(TestCase):
    def test_letter_before_equipment_in_route(self):
        text = "Platform 2\r\nK Elevator\r\nTicket Gate\r\nW Lift\r\nExit 5"
        refs = list(references(text))
        self.assertEqual([r["to"] for r in refs], ["K", "W"])
        for r in refs:
            self.assertEqual(text[r["offset"]], r["to"])

    def test_no_prose_or_next_step_confusion(self):
        for text in ("Use a lift to proceed.", "Gate\na lift\nExit 3", "Route\nElevator\n4 Platform",
                     "Gate\nElevator\nJ Concourse", "Zone E Elevator 3 is closed."):
            self.assertEqual(list(references(text)), [])

    @patch("focused_reader.classify", return_value="USE")
    def test_all_distractors_count_against_model(self, classify):
        text = "Gate 6\nD Elevator\nLift 02\nExit 8\nGate 6"
        votes = route.infer(text, {})
        self.assertEqual(len(votes), 5)
        self.assertEqual(classify.call_count, 4)
        scores = route.compare(["A"], route.exact_steps(text), votes)
        self.assertEqual(scores["model"], ["02", "6", "8", "D"])
        self.assertEqual(scores["combined"], ["02", "A", "D"])
