import unittest

import context_reader
from tools.read_outage import read


class ContextTest(unittest.TestCase):
    def check(self, text):
        return read(text, "context")

    def test_description_retains_source_offsets(self):
        text = "Lift 42 is closed. Use the other lift near platform 1."
        result = self.check(text)
        self.assertEqual(result["recommended_ids"], [])
        self.assertEqual(result["descriptive_review"], ["Use the other lift near platform 1"])
        a,b = result["description_spans"][0]
        self.assertEqual(text[a:b], result["descriptive_review"][0])

    def test_conditional_hours_keep_original_offsets(self):
        for hours in ("9.30", "09.30", "13.05", "17:45"):
            phrase = f"Nur ab {hours} Uhr den Aufzug am Markt nutzen"
            text = f"🚇 Aufzug 8 außer Betrieb. {phrase}. Bus 1 fährt."
            result = self.check(text)
            self.assertEqual(result["descriptive_review"], [phrase])
            self.assertEqual(result["recommended_ids"], [])

    def test_time_cannot_split_a_prohibition(self):
        result = self.check("Do not after 9.30 use the lift near the bridge.")
        self.assertEqual(result["descriptive_review"], [])

    def test_end_of_sentence_still_separates_a_warning(self):
        result = self.check("The lift is unavailable until 10.30. Use the other lift by the gate.")
        self.assertEqual(result["descriptive_review"], ["Use the other lift by the gate"])

    def test_header_and_instructions_have_independent_roles(self):
        result = self.check("Central Elevator 67 (street to concourse) unavailable.\nUse elevator 67.")
        self.assertEqual(result["recommended_ids"], ["67"])
        self.assertEqual(result["conflicts"][0]["id"], "67")
        self.assertIn("Hold",result["review"])

    def test_status_and_delayed_action(self):
        text = "Detour: Elevator 52 (level 3 to the bridge) is out of service. Take elevator 37."
        self.assertEqual(self.check(text)["recommended_ids"], ["37"])
        self.assertEqual(self.check("Detour: Use EL76 only after it reopens.")["recommended_ids"], [])

    def test_direct_and_location_legs(self):
        text = "Use EL77 to reach the concourse. Walk west. The elevator (EL95) is located at the corner."
        result = self.check(text)
        self.assertEqual(result["recommended_ids"], ["EL77", "EL95"])
        self.assertEqual(result["description_spans"], [])

    def test_no_invented_station_prefix(self):
        result = self.check("Use elevator 411X by the gate.")
        self.assertEqual(result["recommended_ids"], ["411X"])
        self.assertEqual(result["source_forms"]["411X"], "411X")

    def test_prohibitions(self):
        for text in ("Do not use the lift at the rear.", "Use the bus as the lift is broken.",
                     "The lift is unavailable. Use bus 7.", "Never use EL771."):
            with self.subTest(text=text):
                result = self.check(text)
                self.assertEqual((result["recommended_ids"],result["description_spans"]), ([],[]))
