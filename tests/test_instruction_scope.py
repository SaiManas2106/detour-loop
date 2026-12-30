import unittest

import assistance_review as reader
import instruction_scope
import notice_demo
from tools import read_outage
from tools import access_check
from tools import scope_stress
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

    def test_explicit_following_requirement_stops_at_other_referents(self):
        lead = "Take lift 83 to level 2."
        for rule in ("This lift requires a security pass.", "An access card is needed to board this elevator."):
            text = lead + " " + rule + " Take lift 09."
            out = self.read(text)
            item, = out["qualified"]
            self.assertEqual(["83"], item["ids"])
            self.assertIn(rule[:-1], text[slice(*item["span"])])
            self.assertTrue(reader.compare(out, out["model"])["hold"])
            comparison = notice_demo.inspect(text, lead + " Take lift 09.")
            self.assertEqual(["83"], comparison["prose"]["qualifier"]["omitted"])
        for other in (" A badge is required to use this exit.", " This lift requires no badge.",
                      "\n\nThis elevator requires a badge.", " This lift requires a badge only after 6.",
                      " A badge is not needed to ride this lift."):
            self.assertFalse(self.read(lead + other)["condition_spans"])
        self.assertFalse(self.read("Take lift 8 or lift 9. This lift requires a badge.")["condition_spans"])

    def test_waiver_does_not_mask_any_other_instruction(self):
        text = "Use elevator ０５ to level 2 (no access card required)."
        out = self.read(text)
        self.assertEqual(["05"], out["model"])
        self.assertEqual("０５", text[slice(*out["evidence"]["05"])])
        self.assertFalse(out["condition_spans"])
        for s in ("Do not " + text, "For staff only. " + text, "Elevator 05 is closed. " + text,
                  text + " Delivery only.", text.replace("required", "required after hours"),
                  text.replace("no ", ""), text.replace("level 2", "lift 17")):
            self.assertEqual(s, instruction_scope.reading_context(s))
            earlier = reader.predict_instructions(s, self.weights)["model"]
            self.assertEqual(earlier, reader.predict_relations(s, self.weights)["model"])
            # An access-card waiver doesn't cancel a separate staff restriction.
            if s.startswith("For staff only."):
                self.assertEqual(["05"], earlier)
                self.assertEqual([], self.read(s)["model"])
            else:
                self.assertEqual(earlier, self.read(s)["model"])

    def test_plain_sign_is_distinct_from_a_lift_direction(self):
        text = "Follow the sign access to D3-M9 where you can take lift 08 to level 3."
        out = self.read(text)
        self.assertEqual(["08"], out["model"])
        self.assertEqual("sign", out["review_only"][0]["reason"])
        self.assertTrue(reader.compare(out, ["08"])["hold"])
        for location in ("access to lift D3", "for elevator G7", "access to D3-09", "access to D3/M9"):
            s = f"Follow the sign {location} where you can use lift 21."
            self.assertEqual(reader.predict_instructions(s, self.weights)["model"], self.read(s)["model"])

    def test_synthetic_wording_changes_keep_the_printed_lift(self):
        examples = list(scope_stress.cases())
        self.assertEqual(54, len({text for _, text, _, _ in examples}))
        for category, text, key, required in examples:
            with self.subTest(category=category, text=text):
                result = self.read(text)
                self.assertEqual([key], result["model"])
                self.assertEqual(required, bool(result["condition_spans"]))
                if required:
                    self.assertTrue(reader.compare(result, [key])["hold"])
