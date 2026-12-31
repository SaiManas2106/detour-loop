from unittest import TestCase

from evidence_scope import applicability, challenge, review
from semantic_review import evaluate


def compare(q, a, b, values=((-4, -2), (4, 3))):
    lines = {"one": a, "two": b}
    result = evaluate(q, lines, ["one"], dict(zip(lines, values)))
    return review(q, lines, result)


class ScopeRules(TestCase):
    def test_matching_windows_and_boundaries(self):
        for stamp, first in [("00:01", True), ("11:59 am", True), ("noon", False), ("12 PM", False), ("15:01", False)]:
            q = "Which elevator on Tuesday at " + stamp + "?"
            lines = {"a": "Use lift 79 before noon on Tuesdays.", "b": "From noon Tuesday use lift 21."}
            base = evaluate(q, lines, list(lines), {"a": (1, 0), "b": (1, 0)})
            s = review(q, lines, base)
            self.assertEqual(s.preferred, "a" if first else "b")
            self.assertEqual(tuple(s.differences.values()), (("time window",),))
            self.assertEqual(s.visible, ("a", "b"))
            self.assertEqual(s.prompts, ())
            self.assertIsNone(s.compare)

    def test_midnight_and_overnight_service_days(self):
        line = "Bus 55 runs Fri-Sun from 23:30 to 01:15."
        for day, stamp, match in (("Mon", "00:30", True), ("Fri", "01:00", False), ("Sat", "23:30", True),
                                  ("Sun", "01:15", False), ("Mon", "23:45", False)):
            test = applicability(f"Where is bus 55 at {stamp} on {day}?", line)
            self.assertEqual(bool(test.conflicts), not match, (day, test))
        self.assertIn("time window", applicability("Which tram at 9 am?", "Tram A runs after 9 am.").conflicts)
        self.assertFalse(applicability("Which tram at 9 am?", "Tram A runs from 9 am.").conflicts)

    def test_unknown_multi_window_and_multileg_queries_abstain(self):
        for q, line in [
            ("Which lift at 08:15?", "Lift A runs 06:00 to 07:00 and 10:00 to 11:00."),
            ("Which lift at 06:00?", "Lift B opens at 10:00 except during events."),
            ("Which two lifts serve the full trip into and out of the station?", "Use the exit lift only."),
            ("Which bus runs on Saturday?", "On weekdays take the bus, otherwise use the ramp."),
            ("Can the replacement bus take me to the terminal?", "Your train will be replaced by a shuttle."),
            ("When does the entrance reopen?", "This entrance is closed."),
            ("Is the elevator restricted to staff?", "The elevator is staff only."),
            ("Which lift can the crew use?", "Lift 4 is for crew only."),
            ("Is this bus wheelchair accessible?", "No, this bus is not wheelchair accessible."),
        ]:
            self.assertFalse(applicability(q, line).conflicts, (q, line))

    def test_direction_mode_and_access_mismatches(self):
        checks = [
            ("Which exit do I use?", "Use the south entrance.", "travel direction"),
            ("Which northbound train should I take?", "For southbound trains go outside.", "bound direction"),
            ("How do I go to King Street?", "From King Street walk down the alley.", "origin or destination"),
            ("Which elevator for the street?", "The elevator is for freight only.", "passenger access"),
            ("How do I leave without using stairs?", "Use the stairs and leave the station.", "excluded equipment"),
            ("Which step-free gate to the pier?", "The gate to the pier is not accessible.", "step-free access"),
            ("Which lift without a permit?", "Lift 11 requires a permit.", "credential required"),
            ("Which lift without a badge?", "The lift is employees only.", "passenger access"),
            ("Where is the local bus?", "The express bus stops outside.", "service pattern"),
            ("Where does route A91 stop?", "Route A19 goes past the park.", "service ID"),
            ("What time for train 8?", "The ferry runs at noon.", "service type"),
            ("Where can I board the evening shuttle?", "Daytime buses start at bay Z.", "part of day"),
        ]
        for q, line, why in checks:
            self.assertIn(why, applicability(q, line).conflicts, q)
        self.assertFalse(applicability("Which lift without a permit?", "Lift 11, no permit required.").conflicts)
        self.assertFalse(applicability("Which lift at the station?", "Lift 11 is no longer staff only.").conflicts)

    def test_contradictory_hint_is_context_only_and_no_guard_is_dropped(self):
        s = compare("Which bus at 19:00?", "The bus runs from noon.", "The bus runs until 18:00.")
        self.assertIsNone(s.compare)
        self.assertEqual(s.contextual, ("two",))
        self.assertEqual(s.visible, s.original.visible)
        other = compare("How much for a tram ticket?", "Use the ramp.", "Tram tickets are sold downstairs.")
        self.assertTrue(other.original.missing)
        self.assertIsNone(other.compare)
        self.assertIn("two", other.visible)
        self.assertEqual(other.original.action, "ask")

    def test_same_proposal_with_equal_model_scores_and_reverse_direction(self):
        q = "Which bus to the airport at 16:00?"
        a = "Until 15:00 use bus 60 to the airport."
        b = "From 15:00 use bus 25 to the airport."
        score = (1, 1)
        self.assertEqual(challenge(q, a, b, score, score), (False, True))
        self.assertEqual(challenge(q, b, a, score, score), (False, False))
        self.assertEqual(compare(q, a, b, (score, score)).compare, "two")

    def test_no_choice_between_two_matching_lines_or_after_withdrawal(self):
        q = "Which passenger elevator can I take?"
        lines = {"x": "The elevator is staff only.", "y": "Public elevator 9.", "z": "Public elevator 4."}
        def score():
            return review(q, lines, evaluate(q, lines, ["x"], {k: (1, 1) for k in lines}))
        self.assertIsNone(score().compare)
        del lines["z"]
        self.assertEqual(score().compare, "y")
        before = score().original
        del lines["y"]
        self.assertIsNone(score().compare)
        self.assertNotIn("y", review(q, lines, before).visible)
