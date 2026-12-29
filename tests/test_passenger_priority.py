import unittest

import assistance_review as reader
import notice_demo
import nordic_access
from tools import read_outage


class TestPassengerPriority(unittest.TestCase):
    def test_scoped_evidence_is_printed_and_not_a_lift_id(self):
        for body, need, action, reason in (
                ("🚄 Bestill assistanse\nDu må sende inn skjemaet minst 10 timer før avgang.",
                 "assistanse", "sende inn", "booking"),
                ("Ved særlige behov bør du varsle oss i forkant.", "særlige behov", "varsle", "booking"),
                ("Bruk knappen ved døren hvis du har rullestol.", "rullestol", "Bruk", "signal"),
                ("Rullestoler må festes før avgang.", "Rullestoler", "må festes", "secure"),
                ("Ledsagning vid byte. Bokningen ska göras innan du åker.", "Ledsagning", "Bokningen", "booking")):
            with self.subTest(body=body):
                out = notice_demo.inspect(body)
                item = out["advice"][0]
                self.assertEqual(body[slice(*item["audience"])], need)
                self.assertEqual(body[slice(*item["action"])], action)
                self.assertEqual(item["reason"], reason)
                self.assertFalse(out["suggested"] or out["passenger_cue"])
                self.assertEqual(out["advice"], read_outage.read(body, "copy")["advice"])

    def test_keep_manual_check_on_uncertainty_or_operational_wording(self):
        for text in ("Wheelchair spaces are only available on the lower deck.",
                     "Ved rullestolrampen må du vente.", "Kørestol i bussen.",
                     "The bus is equipped with a ramp. Contact us for wheelchair assistance.",
                     "Un fauteuil roulant peut passer par la rampe si le quai est libre."):
            with self.subTest(text=text):
                notice = notice_demo.inspect(text)
                self.assertTrue(notice["conditions"] or notice["passenger_cue"])

    def test_quiet_inventory_only_and_preserve_every_other_output(self):
        weights = reader.load()
        for text in ("Bussene har egne rullestolplasser og lavgulv.",
                     "Les bus du réseau sont équipés de rampes pour fauteuils roulants.",
                     "Our coaches are equipped with wheelchair ramps.",
                     "Der er plads til kørestol og en rampe ved døren."):
            with self.subTest(text=text):
                previous = reader.predict_nordic(text, weights)
                self.assertTrue(nordic_access.cue(text, previous))
                self.assertEqual(reader.predict(text, weights), previous)
                self.assertIsNone(notice_demo.inspect(text)["passenger_cue"])
                self.assertNotIn("passenger_cue", read_outage.read(text, "copy"))

    def test_do_not_extend_an_access_heading_past_a_break_or_an_unrelated_booking(self):
        for end in ("\n\nDu må bestille senest før avgang.", "\nDu må bestille mat før avgang.",
                    "\nIkke kontakt oss før reisen.", " | Du må bestille i forkant.",
                    "\n• Du må sende inn skjemaet før avgang.", "\nDu må bestille parkering i forkant."):
            text = "Assistanse" + end
            with self.subTest(text=text):
                self.assertFalse(notice_demo.inspect(text)["advice"])
