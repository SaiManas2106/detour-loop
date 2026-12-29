import unittest

import assistance_review as reader
import notice_demo


class NorthernAdviceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def test_require_action_access_need_and_timing(self):
        for text, audience, action in (
                ("🚊 Boka ledsagning senast två dygn innan resan.", "ledsagning", "Boka"),
                ("Ønsker du hjelp på stasjonen, kontakt oss i god tid.", "hjelp", "kontakt"),
                ("Rejser du med kørestol, skal du ringe til os på forhånd.", "kørestol", "ringe"),
                ("Ledsagning finns på stationen. Kontakta oss i förväg.", "Ledsagning", "Kontakta"),
                ("Bestill assistanse på forhånd ved togbytte.", "assistanse", "Bestill"),
                ("Du må bestille hjelp for å komme om bord.", "hjelp", "bestille")):
            with self.subTest(text=text):
                out = notice_demo.inspect(text)
                self.assertTrue(out["conditions"])
                self.assertIsNone(out["passenger_cue"])
                item = out["advice"][0]
                self.assertEqual(text[slice(*item["audience"])], audience)
                self.assertEqual(text[slice(*item["action"])], action)
                self.assertEqual(out["suggested"], [])

    def test_controls_preserve_old_decisions(self):
        for text in ("Bussen har en ramp för rullstol.", "Du behöver inte boka ledsagning i förväg.",
                     "Bestilling af assistance er ikke nødvendig.", "Du kan ta rullestol med uten å bestille.",
                     "Rullstolar finns. Kontakta oss om parkering i förväg.",
                     "Hjelp med passord til appen må bestilles før reisen.",
                     "Du skal bestille bord på forhånd.", "Ring oss om du trenger hjelp.",
                     "Bestill billetten i god tid.", "Rullstolen är ledig.\n\nRing oss senast kl 18.",
                     "Booking of wheelchair space is not required.", "Do not use lift 12. Take lift 09."):
            with self.subTest(text=text):
                self.assertEqual(reader.predict(text, self.weights), reader.predict_advice(text, self.weights))

    def test_cue_is_optional_and_only_marks_specific_needs(self):
        self.assertIsNone(notice_demo.inspect("Ta kontakt om du trenger hjelp.")["passenger_cue"])
        text = "Det finns plats för rullstol."
        out = notice_demo.inspect(text)
        self.assertEqual(text[slice(*out["passenger_cue"])], "rullstol")
        self.assertFalse(out["conditions"])
