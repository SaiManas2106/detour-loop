import unittest

import notice_reader
from tools import warning_check
from tools.read_outage import read


class WarningCheck(unittest.TestCase):
    def test_artificial_contrasts(self):
        before, after = warning_check.check(list(warning_check.cases()))
        self.assertEqual(before, (48, 48, 0))
        self.assertEqual(after, (48, 0, 0))

    def test_same_id_has_two_independent_roles(self):
        text = "Detour: Do not use lift 7 to enter. To exit, use lift 7."
        data = notice_reader.predict(text, notice_reader.load())
        self.assertEqual(data["model"], ["7"])
        self.assertEqual(data["warnings"][0]["span"][0], text.index("7"))
        self.assertEqual(data["evidence"]["7"][0], text.rindex("7"))

    def test_explicit_warning_in_multiple_languages(self):
        for phrase in ("N’utilisez pas l’ascenseur 5.", "Bitte nutzen Sie nicht den Aufzug 5.",
                       "Please don’t use lift #5.", "Avoid elevator 5."):
            with self.subTest(phrase=phrase):
                result = read("Detour: " + phrase, "notice")
                self.assertEqual(result["recommended_ids"], [])
                self.assertEqual(result["warnings"][0]["id"], "5")

    def test_prohibition_does_not_cross_instructions(self):
        result = read("Detour: Do not use lift 1 or 2. Take lift 3.", "notice")
        self.assertEqual(result["recommended_ids"], ["3"])
        self.assertEqual([r["id"] for r in result["warnings"]], ["1", "2"])

    def test_conflicts_keep_both_offsets(self):
        result = read("Affected equipment: Elevator 29\nDetour: Use elevator 29.", "notice")
        self.assertEqual(result["conflicts"][0]["id"], "29")
        self.assertEqual(len(result["source_spans"]["29"]), 2)
        self.assertFalse(result["warnings"])
