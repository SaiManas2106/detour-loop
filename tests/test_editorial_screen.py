import copy
import unittest

import assistance_review as reader
import entry_review
import notice_demo
from tools import read_outage


class EditorialScreenTest(unittest.TestCase):
    def test_conflict_on_another_line_is_visible_but_never_green(self):
        for code in ("０１", "A8", "17"):
            text = f"🚉 Take lift {code}.\nLift {code} is currently under maintenance."
            with self.subTest(text=text):
                raw = reader.predict_paragraph(text, reader.load())
                before = copy.deepcopy(raw)
                screened = entry_review.editorial_screen(text, raw)
                self.assertEqual(raw, before)
                self.assertEqual(len(raw["model"]), 1)
                self.assertFalse(screened["model"])
                item, = screened["review_only"]
                self.assertEqual("work", item["reason"])
                self.assertEqual(code, text[slice(*item["span"])])
                self.assertEqual(code, text[slice(*item["proposal"])])
                self.assertNotEqual(item["span"], item["proposal"])
                desk = notice_demo.inspect(text, text, raw["model"][0])
                self.assertEqual(["check", "check"], [m["role"] for m in desk["marks"]])
                for check in ("prose", "copied"):
                    self.assertTrue(desk[check]["hold"])
                    self.assertNotEqual("same", desk[check]["status"])
                self.assertFalse(desk["affected"])

    def test_do_not_extend_an_assertion_to_another_id_or_a_hypothesis(self):
        for caveat in ("Lift 19 is not under repair.", "Lift 19 was under repair.",
                       "When lift 19 is under repair, ask for help.", "Lift 19 is under repair?",
                       "Lift 190 is undergoing renovations.", "Lift 19A is under renovation.",
                       "If lift 19 is under maintenance, use lift 32.", "Lift 19 is back in service."):
            with self.subTest(caveat=caveat):
                desk = notice_demo.inspect("Take lift 19. " + caveat)
                self.assertIn("19", desk["suggested"])
                self.assertEqual([], desk["review_only"]["notice"])

    def test_delivery_scope_needs_heading_and_support_and_stops_before_public_instructions(self):
        for boundary in ("\nPassenger access\n", "\n\n", "\nPublic lifts\n", "\n| Hall |\n"):
            source = ("Loading dock information\r\nUse service elevator 17.\r\n"
                      "Take elevator 24 to the lobby." + boundary + "Use elevator 42.")
            with self.subTest(boundary=boundary):
                desk = notice_demo.inspect(source)
                self.assertEqual(["42"], desk["suggested"])
                self.assertEqual(["17", "24"], [r["id"] for r in desk["review_only"]["notice"]])
                report = read_outage.read(source, "copy")
                self.assertEqual(["42"], report["recommended_ids"])
                self.assertEqual(["42"], list(report["recommendation_spans"]))
                self.assertEqual(desk["review_only"]["notice"], report["review_only"])
                self.assertIn("Hold for review", report["review"])
        for header in ("Loading dock information", "Visit the loading dock.", "Public lobby"):
            result = notice_demo.inspect(header + "\nUse elevator 42.")
            self.assertEqual([], result["review_only"]["notice"])
            self.assertEqual(["42"], result["suggested"])
        # A stronger cargo rule already caught these. Preserve its reason.
        original = notice_demo.inspect("Loading bay instructions:\nUse service elevator 17.\nTake elevator 24.")
        self.assertEqual(["17", "24"], original["goods"])
        self.assertEqual([], original["review_only"]["notice"])

    def test_draft_only_conflict_retains_original_recommendation(self):
        source = "Take lift 19."
        draft = "Take lift 19. Lift 19 is undergoing modernization."
        result = notice_demo.inspect(source, draft)
        self.assertEqual(["19"], result["suggested"])
        self.assertEqual([], result["review_only"]["notice"])
        self.assertEqual("19", result["review_only"]["draft"][0]["id"])
        self.assertTrue(result["prose"]["hold"])
        self.assertNotEqual("same", result["prose"]["status"])
        self.assertEqual([], read_outage.read(draft, "copy")["recommended_ids"])
