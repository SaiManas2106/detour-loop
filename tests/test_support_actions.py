import unittest

import assistance_review as reader
import notice_demo
from tools import read_outage


class AssistanceActionTest(unittest.TestCase):
    def test_explicit_need_and_action(self):
        for s in ("If you need extra help boarding, ask one of the crew.",
                  "You must book at least two days ahead if traveling with a wheelchair.",
                  "Bei Reisen mit Rollstuhl ist eine Anmeldung erforderlich.",
                  "Si vous avez un handicap, veuillez contacter notre équipe.",
                  "Para pasajeros con movilidad reducida, puede reservar su asistencia."):
            with self.subTest(s=s):
                result = reader.predict(s, reader.load())
                self.assertTrue(result["condition_spans"])
                self.assertTrue(reader.compare(result, [])["hold"])
                self.assertEqual([], result["model"])

    def test_do_not_suggest_a_substitute_with_conflicting_roles(self):
        for text, code in (("Alternative lift 82 for freight only.", "82"),
                           ("대체 승강기: 08호기(화물용)", "08")):
            out = read_outage.read(text, "copy")
            self.assertEqual([code], out["substitute_check"][0]["ids"])
            self.assertEqual([], out["recommended_ids"])
            self.assertIn("passenger authorization", out["review"])
            self.assertEqual(out["substitute_check"], notice_demo.inspect(text)["substitute_check"])
        separate = "Use lift 18 instead. Lift 20 for freight only."
        self.assertNotIn("substitute_check", read_outage.read(separate, "copy"))

    def test_amenities_and_unrelated_actions(self):
        for text in ("Our staff can provide assistance.", "All the buses are wheelchair friendly.",
                     "Wheelchair access at reception. Contact the driver about parking.",
                     "Please ask one of our staff for the timetable.",
                     "If you need assistance with registration, the office opens at ten."):
            with self.subTest(text=text):
                self.assertFalse(reader.predict(text, reader.load())["condition_spans"])
