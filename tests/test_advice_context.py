import unittest

import assistance_review as reader
import notice_demo
from tools import read_outage


class TestAdviceContext(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def test_need_and_action_have_separate_source_offsets(self):
        for text, audience, action in (
                ("♿ Wheelchairs are available at the terminal. Let us know your needs when you book.",
                 "Wheelchairs", "Let us know"),
                ("Le car dispose de deux places pour fauteuils roulants. La réservation de ce service est obligatoire.",
                 "fauteuils roulants", "réservation"),
                ("Clientes con movilidad reducida. Para solicitar este servicio reserve con 24 horas de antelación.",
                 "movilidad reducida", "solicitar"),
                ("Wheelchair assistance\nContact us at least 12 hours ahead.", "Wheelchair", "Contact")):
            with self.subTest(text=text):
                out = read_outage.read(text, "copy")
                item = out["advice"][0]
                self.assertEqual(text[slice(*item["audience"])], audience)
                self.assertEqual(text[slice(*item["action"])], action)
                self.assertTrue(item["adjacent"])
                self.assertEqual(out["recommended_ids"], [])
                self.assertEqual(notice_demo.inspect(text)["advice"], out["advice"])

    def test_service_duty_and_companion(self):
        for text in ("Per l’assistenza, avvisate il personale almeno 12 ore prima della partenza.",
                     "The terminal is accessible by wheelchair. You must be accompanied by a member of staff.",
                     "Wheelchair users must be able to transfer from their chair.",
                     "Pour les personnes à mobilité réduite, la réservation est obligatoire."):
            with self.subTest(text=text):
                row = reader.predict(text, self.weights)
                self.assertTrue(row["condition_spans"])
                self.assertTrue(reader.compare(row, [])["hold"])

    def test_no_transfer_through_an_unrelated_sentence_or_break(self):
        for end in (".\n\n", "?\n", ". The shop opens at noon. ", " | ", ".\n• ", ".\n1. "):
            text = "Wheelchairs are available" + end + "Let us know your needs when you book."
            with self.subTest(text=text):
                self.assertFalse(reader.predict(text, self.weights).get("advice"))

    def test_controls_preserve_equipment_and_avoid_extra_work(self):
        for body in ("Please reserve a table at the restaurant in advance.",
                     "Booking is not required.", "Contact us about tickets before you travel.",
                     "Ask in advance about parking.", "Please let us know your feedback.",
                     "Call us to arrange your bike at least two hours before travel.",
                     "The train has accessible washrooms.", "Please book a seat by the window."):
            with self.subTest(body=body):
                t = "Wheelchair spaces are available. " + body
                a, b = [fn(t, self.weights) for fn in (reader.predict_actions, reader.predict)]
                self.assertEqual(a, b)

    def test_same_equipment_cannot_hide_a_lost_request(self):
        draft = "Wheelchairs are available here. Take lift 09."
        src = draft.replace("here.", "here. Let us know your needs when you book.")
        result = notice_demo.inspect(src, draft)
        self.assertEqual(result["suggested"], ["09"])
        self.assertTrue(result["prose"]["qualifier"]["different"])
        self.assertNotEqual(result["prose"]["status"], "same")
        self.assertNotIn("09", result["qualified"][0]["ids"])
