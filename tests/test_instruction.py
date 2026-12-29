from unittest import TestCase

from notice_demo import inspect
from tools.instruction_audit import edits,summary


class InstructionTests(TestCase):
    def compare(self,notice,draft,status):
        result=inspect(notice,draft)["prose"]
        self.assertTrue(result["hold"])
        self.assertEqual(result["status"],status,result)
        return result.get("assignment",{})

    def test_move_complete_instructions_or_change_the_introductions(self):
        for x,y in (("84","05"),("A07","B11"),("08","14")):
            out=f"take lift {x} to the plaza."
            back=f"take lift {y} to the platform."
            text=f"To exit, {out}\nTo board, {back}"
            unchanged=f"To board, {back}\nTo exit, {out}"
            changed=f"To board, {out}\nTo exit, {back}"
            self.assertEqual(self.compare(text,unchanged,"same")["kind"],"aligned")
            proof=self.compare(text,changed,"changed")
            self.assertEqual(proof["kind"],"direction")
            self.assertEqual(text[slice(*proof["label"])],"To exit,")
            self.assertEqual(text[slice(*proof["notice"])].strip(),"To exit, "+out)
            self.assertEqual(changed[slice(*proof["draft"])].strip(),"To exit, "+back)

    def test_repeated_recommendation_and_unicode_positions(self):
        notice="🚇 Lift 04 is unavailable. Use lift 12 to the hall. Take lift 13 to exit. Use lift 12 to return."
        draft=notice.replace("lift 12 to the hall","lift 13 to the hall")
        proof=self.compare(notice,draft,"changed")
        self.assertEqual(proof["kind"],"position")
        self.assertEqual(notice[slice(*proof["left"])],"12")
        self.assertEqual(draft[slice(*proof["right"])],"13")

    def test_station_and_platform_digits_are_not_lift_slots(self):
        text="Take lift 12 to platform 4. Take lift 13 to platform 8."
        draft=text.replace("platform 4","platform 8").replace("platform 8.","platform 12.")
        self.assertEqual(self.compare(text,draft,"manual")["kind"],"uncertain")

    def test_plain_choice_and_location_qualified_options(self):
        for sep in (" or "," or lift "):
            self.compare("Use lift 21"+sep+"29.","Use lift 29"+sep+"21.","same")
        a="Use lift 21 at the plaza or lift 29 at the park."
        b="Use lift 29 at the plaza or lift 21 at the park."
        self.assertEqual(self.compare(a,b,"changed")["kind"],"position")

    def test_missing_duplicate_or_unclear_links_go_to_editor(self):
        self.compare("Use lifts 15 & 36.","Use lifts 36 & 15.","manual")
        self.compare("To enter, use lift 12. To exit, use lift 13.",
                     "Use lift 12. Use lift 13.","manual")
        text="To exit, use lift 21. To exit, take lift 29."
        self.compare(text,text,"manual")

    def test_no_override_of_blocked_recommendation(self):
        source="Lift 07 is closed. To board, use lift 29. To exit, use lift 31."
        result=self.compare(source,source.replace("lift 29","lift 07"),"hold")
        self.assertFalse(result)

    def test_permutation_preserves_repetition_and_first_distinct_order(self):
        text="Lift 02 unavailable\nUse lift 8, take lift 8 again, then lift 5."
        _,_,draft=next(edits("fiction",text,["5","8"]))
        self.assertEqual(draft,"Lift 02 unavailable\nUse lift 5, take lift 5 again, then lift 8.")

    def test_manual_is_never_an_explicit_detection(self):
        rows=[dict(status="manual",expected=True,exact=True),
              dict(status="changed",expected=None,exact=True)]
        self.assertEqual(summary(rows,"desk"),dict(change=1,change_manual=1,unclear=1,inexact=0))
