import unittest

import assistance_review as reader
import notice_demo
from tools import read_outage


class ApproachReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def read(self, text):
        return reader.predict(text, self.weights)

    def test_incomplete_or_reassigned_labels(self):
        source = "Via the gate: Take lift 09.\nBy bike: Take lift A7."
        for draft, status in (
            ("Take lift 09 or lift A7.", "missing"),
            ("Via the gate: Take lift A7.\nBy bike: Take lift 09.", "changed"),
            ("BY BIKE: Take lift A7.\nVia the gate: Take lift 09.", "matched"),
            (source + "\nBy bike: Take lift 09.", "uncertain"),
            (source.replace("By bike", "By car"), "uncertain"),
        ):
            with self.subTest(draft=draft):
                result = notice_demo.inspect(source, draft)["prose"]
                self.assertTrue(result["hold"])
                self.assertTrue(result["approaches"]["same_ids"])
                self.assertEqual(status, result["approaches"]["status"])

    def test_repeated_source_label_cannot_confirm_a_match(self):
        source = "By car: Take lift 1.\nBy tram: Take lift 2.\nBy tram: Take lift 3."
        self.assertEqual("uncertain", notice_demo.inspect(source, source)["prose"]["approaches"]["status"])

    def test_dont_carry_a_label_across_unrelated_material(self):
        for gap in ("\n", "Office hours\n", "Info | desk\n", "   \r\n"):
            self.assertFalse(self.read("By car:\n" + gap + "Take lift 12.").get("approaches"))
        self.assertFalse(self.read("Take lift 12 to the tram stop.").get("approaches"))
        self.assertFalse(self.read("By car: Take lift 1. By taxi: Take lift 2.").get("approaches"))

    def test_dont_clear_conflicts_when_assignments_match(self):
        text = "By car: Take lift 1.\nBy tram: Take lift 2.\nLift 2 is closed."
        comparison = notice_demo.inspect(text, text)["prose"]
        self.assertTrue(comparison["hold"])
        self.assertEqual("hold", comparison["status"])

    def test_approaches_and_character_positions(self):
        text = "🚈\r\n도보 이용\r\n엘리베이터 ５호기 탑승\r\n자가용 이용\r\n엘리베이터 ６호기 탑승"
        data = read_outage.read(text, "copy")
        self.assertEqual([["5"], ["6"]], [r["ids"] for r in data["approaches"]])
        for item in data["approaches"]:
            a, b = item["span"]
            self.assertTrue(text[a:b].startswith(item["label"]))
            self.assertIn(item["span"], self.read(text)["condition_spans"])

    def test_shorthand_preserves_worker_and_freight_restrictions(self):
        body = "엘리베이터(19호, 20호기) 탑승"
        self.assertEqual(["19", "20"], self.read(body)["model"])
        for label, role in (("Staff only:", "staff"), ("화물 반입", "goods")):
            data = self.read(label + "\n" + body)
            self.assertFalse(data["model"])
            self.assertEqual({"19", "20"}, {r["id"] for r in data[role]})
        for guard in (" 금지", " 방법", " 하지 마세요"):
            self.assertFalse(self.read(body + guard)["model"])

    def test_fixture_is_not_a_ride(self):
        data = self.read("엘리베이터 홀(3, 5호기) 내 무인정산기 이용")
        self.assertFalse(data["model"])
        data = self.read("엘리베이터 7,8호기 이용 (직원 화장실 옆)")
        self.assertEqual(["7", "8"], data["model"])
        self.assertFalse(self.read("Staff only:\n엘리베이터 7,8호기 이용 (직원 화장실 옆)")["model"])

    def test_states_are_neither_directions_nor_hypothetical(self):
        row = self.read("Lift A3 in the north wing is inoperable. Lift 05 is operational and available.")
        self.assertFalse(row["model"])
        self.assertEqual(["A3"], [r["id"] for r in row["affected"]])
        self.assertEqual(["05"], [r["id"] for r in row["availability"]])
        for body in ("If lift 8 is inoperable, call the desk.", "Lift 8 is inoperable?",
                     "Lift 8 is inoperable only if the power is off."):
            self.assertFalse(self.read(body)["affected"])

    def test_scope_of_landmarks_and_conditions(self):
        text = "Use lift 3 located in the west corner of the garage until repairs are complete."
        row = self.read(text)
        self.assertEqual(["3"], row["model"])
        self.assertEqual("west corner of the garage", text[slice(*row["access_points"][0]["place"])])
        self.assertTrue(row["condition_spans"])
        self.assertFalse(self.read("Do not " + text.lower()).get("access_points"))
        self.assertFalse(self.read("Ne pas prendre l’ascenseur situé de l’autre côté du quai.").get("access_points"))

    def test_japanese_first_instruction_and_following_prohibition(self):
        row = self.read("作業員はB6号機（大）を利用し、他のエレベーターは利用しないでください。")
        self.assertEqual(["B6"], [r["id"] for r in row["staff"]])
        self.assertFalse(row["model"])

    def test_unbound_origins_are_hints_only(self):
        text = "🚈 Via the west entrance, take lift 23. If using the riverside gate, take lift 54."
        row = notice_demo.inspect(text, "Take either lift 23 or lift 54.")
        hints = row["entry_review"]["notice"]
        self.assertEqual(["Via the west entrance", "using the riverside gate"],
                         [text[slice(*r["cue"])] for r in hints])
        self.assertFalse(row["entry_review"]["draft"])
        self.assertEqual(self.read(text)["model"], row["suggested"])
        self.assertFalse(row["approaches"])
        report = read_outage.read(text, "copy")
        self.assertIn("by hand", report["review"])
        self.assertEqual(hints, report["entry_review"])
        reverse = notice_demo.inspect("Take lift 23 or lift 54.", text)
        self.assertEqual(hints, reverse["entry_review"]["draft"])

    def test_bound_and_repeated_places_do_not_request_reconciliation(self):
        for text in ("From the garage: Take lift 08.\nFrom the bus stop: Take lift 21.",
                     "Use lift 42. Arrive at the north gate. Return via the NORTH GATE.",
                     "Via the gate, take the stairs. Return through the garage."):
            with self.subTest(text=text):
                self.assertFalse(notice_demo.inspect(text)["entry_review"]["notice"])

    def test_availability_has_readable_context_in_both_display_modes(self):
        text = "Lift 12 is inoperable.\nLift B7 is operational and available."
        item = notice_demo.inspect(text)["availability"][0]
        self.assertEqual(text.splitlines()[1], text[slice(*item["context"])])
        self.assertEqual("B7", text[slice(*item["span"])])

    def test_portable_example_contains_only_checked_answers(self):
        report = notice_demo.arrival_demo({})
        self.assertEqual(["changed", "missing", "matched", "matched"],
                         [d["check"]["status"] for d in report["drafts"]])
        self.assertTrue(all(d["hold"] for d in report["drafts"]))
        self.assertEqual(2, len(report["paragraph"]["hints"]))
