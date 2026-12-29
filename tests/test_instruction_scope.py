import unittest

import assistance_review as reader
import notice_demo
from tools import read_outage
from tools import access_check
from tools.scope_check import shipped


class InstructionScopeTest(unittest.TestCase):
    def test_scoring_retains_joined_sign_as_false_positive(self):
        self.assertEqual("B21C3", access_check.printed_key("B21-C3"))
        for value in ("21-3", "08-04", "X2-5", "See sign B21-C3"):
            self.assertEqual(value, access_check.printed_key(value))
        score = access_check.regional.measure([(
            dict(id="sign", expected=["5"], affected=[]),
            dict(id="sign", recommendations={"B21C3": [0, 6], "5": [9, 10]},
                 affected=[], warned=[], proposals=["5"]))])
        self.assertEqual((1, 1, 0), (score["correct"], score["extra"], score["missed"]))

    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def read(self, text):
        return reader.predict(text, self.weights)

    def test_literal_parenthetical_ride_keeps_offsets(self):
        for label, key in (("０７", "07"), ("A08", "A08"), ("932", "932")):
            s = f"🚉 Gallery (take lift {label} to 3rd floor)"
            with self.subTest(s=s):
                result = self.read(s)
                self.assertEqual([key], result["model"])
                self.assertEqual(label, s[slice(*result["evidence"][key])])
                self.assertFalse(result.get("status_limits"))
                self.assertEqual([key], read_outage.read(s, "copy")["recommended_ids"])

    def test_heading_requires_parallel_actions_without_competing_ids(self):
        a = "● Elevator 13: Go along the hall. Take elevator to the ground floor."
        b = "● Elevator 48: Exit the lobby. Take elevator to the second floor."
        for text in (a + "\r\n" + b, b + "\n" + a):
            self.assertEqual(["13", "48"], self.read(text)["model"])
        for text in (a, a + "\n" + a, a + "\nElevator 48: repairs pending.",
                     a + "\nElevator 48: Take elevator 19 to the second floor.",
                     "Freight only\n" + a + "\n" + b):
            self.assertFalse(set(self.read(text)["model"]) - set(shipped(text, self.weights)["model"]))

    def test_no_new_passenger_id_from_an_exclusion_or_ambiguous_line(self):
        for text in ("Not recommended (take lift 59 to 3rd floor)",
                     "Previous route (take lift 59 to 3rd floor)",
                     "Freight loading\nHall (take lift 59 to 3rd floor)",
                     "Lift 59 is closed. Gallery (take lift 59 to 3rd floor)",
                     "Staff only (take lift 59 to 3rd floor)", "Lift 59: floors 3–6",
                     "Take lift 08 to 13", "Exit 59 (take lift to 3rd floor)",
                     "Lobby (take lift 59–62 to 3rd floor)", "Platform (take lift 59 to 3rd floor)?"):
            self.assertEqual(shipped(text, self.weights)["model"], self.read(text)["model"], text)

    def test_an_entry_cue_preserves_its_own_lift(self):
        text = "From parking lot A, take lift 34.\nFrom parking lot B, take lift 13."
        result = self.read(text)
        self.assertEqual([["34"], ["13"]], [q["ids"] for q in result["qualified"]])
        self.assertTrue(reader.compare(result, result["model"])["hold"])
        result = notice_demo.inspect(text, "Take lifts 13 and 34.")
        self.assertTrue(result["prose"]["hold"])
        self.assertCountEqual(result["prose"]["qualifier"]["omitted"], ["13", "34"])

    def test_assistance_heading_keeps_its_boundary(self):
        header = "If a lift is needed:"
        step = "Continue into the hall and use lift #08 to the second floor."
        s = f"{header}\r\n{step}\r\nTake lift 19."
        result = self.read(s)
        entry, = result["qualified"]
        self.assertEqual(["08"], entry["ids"])
        self.assertEqual(header + "\r\n" + step, s[slice(*entry["span"])])
        for gap in ("\n\n", "\nPassenger map\n", "\n| Hall |\n"):
            self.assertFalse(self.read(header + gap + "Take lift 2.")["condition_spans"])

    def test_destination_is_not_an_origin_and_a_hold_never_confirms_status(self):
        for s in ("Take lift 46 to reach the upper level.", "Take lift 3 to the main entrance."):
            self.assertFalse(self.read(s)["condition_spans"])
        s = "Lift 83 is undergoing repairs. Take lift 83."
        self.assertFalse(self.read(s)["model"])
        self.assertTrue(reader.compare(self.read(s), [])["hold"])
        self.assertFalse(self.read(s)["affected"])

    def test_check_wayfinding_code_without_hiding_lift_in_a_quote(self):
        for left, right in (('“', '”'), ('"', '"'), ('‘', '’')):
            s = f"🚉 Follow the sign {left}access to R6-K3{right} where you can take lift 11 to the second floor."
            old = reader.predict_instructions(s, self.weights)
            new = self.read(s)
            self.assertEqual(["11"], new["model"])
            if "R6K3" in old["model"]:
                entry, = new["review_only"]
                self.assertEqual("sign", entry["reason"])
                self.assertEqual("R6-K3", s[slice(*entry["span"])])
                self.assertTrue(reader.compare(new, ["11"])["hold"])
        self.assertIn("T3", self.read('Follow the sign “take elevator T3” to the west exit.')["model"])

    def test_restriction_in_parentheses_survives_without_spreading_to_other_lifts(self):
        s = "Take lift 55 to level 3 (swipe access required). Take lift 08."
        out = self.read(s)
        item, = out["qualified"]
        self.assertEqual(["55"], item["ids"])
        self.assertEqual(s.split(".")[0], s[slice(*item["span"])])
        self.assertTrue(reader.compare(out, out["model"])["hold"])
        draft = notice_demo.inspect(s, s.replace(" (swipe access required)", ""))
        self.assertEqual(["55"], draft["prose"]["qualifier"]["omitted"])
        for note in ("no key card required", "badge not required", "key card optional"):
            self.assertFalse(self.read(f"Take lift 08 ({note}).")["condition_spans"])
        self.assertFalse(self.read("Take lift 08. Parking (badge required).")["condition_spans"])
