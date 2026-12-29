from unittest import TestCase

import assistance_review
from notice_demo import inspect
from status_board import outage_ids
from tools import operator_gate


class BoardTests(TestCase):
    def test_explicit_unavailable_entry_on_its_own(self):
        for text, key in (("Central spor 5 Elevator 019: Ude af drift", "019"),
                          ("East Lift B8 platform 7: Out of service", "B8"),
                          ("🚉 Harbour Elev. 62 ved kajen: Taget ud af drift permanent", "62")):
            with self.subTest(text=text):
                [(actual, (a, b))] = outage_ids(text)
                self.assertEqual((actual, text[a:b]), (key, key))
                decision = inspect(text, lift_ids=key)["copied"]
                self.assertEqual(decision["affected"], [key])
                self.assertTrue(decision["hold"])

    def test_status_heading_required_for_estimates(self):
        text = "🚈 Elevatorer ude af drift:\r\n  City Elev. 04 spor 18: Forventes i drift den 30.05.30"
        [(key, (a, b))] = outage_ids(text)
        self.assertEqual(text[a:b], "04")
        self.assertEqual(inspect(text, "Use lift 04.")["prose"]["blocked"], [key])
        self.assertEqual(inspect(text)["suggested"], [])
        self.assertFalse(inspect(text, lift_ids="18")["copied"]["affected"])
        self.assertFalse(inspect(text, lift_ids="30")["copied"]["affected"])

    def test_estimates_do_not_leak_between_sections(self):
        row = "West Lift 8: Expected back in service on 3/5/27"
        header = "Lifts out of service:\n"
        self.assertEqual(len(list(outage_ids(header + row))), 1)
        for prefix in ("", "Future work:\n", header + "\n", header + "Other stations\n",
                       "No lifts out of service:\n"):
            self.assertEqual(list(outage_ids(prefix + row)), [])
        self.assertEqual([k for k, _ in outage_ids(header + "West Lift 7: Closed\n" + row)], ["7"])

    def test_abstain_on_ambiguous_locations_and_status(self):
        for line in ("City spor 4/5: Ude af drift", "North Lift 12 or 13: Out of service",
                     "If lift 16: Closed", "Use Lift A4: Out of service",
                     "North Elevator 12: Closed if flooding", "Track 4 elevator 2: Not closed",
                     "Lift 06-3: Closed", "Engineers near Lift 1: Unavailable",
                     "Lift 8 by lift 2: Unavailable", "Lift 6: Ude af drift fra i morgen",
                     "Lift 12 at platform 2 and 4: Closed", "Lift 9: Closed yesterday"):
            with self.subTest(line=line):
                self.assertEqual(list(outage_ids(line)), [])

    def test_do_not_silently_remove_conflicting_recommendations(self):
        text = "North Lift 28 platform 9: Out of service\nUse lift 28."
        result = assistance_review.predict(text, assistance_review.load())
        self.assertEqual(result["model"], ["28"])
        [match] = result["conflicts"]
        self.assertEqual(match["affected_spans"], [[text.index("28"), text.index("28")+2]])
        self.assertEqual(match["recommendation_span"], [text.rindex("28"), text.rindex("28")+2])
        self.assertEqual(inspect(text.replace("Use lift 28", "Use lift 07"))["suggested"], ["07"])

    def test_operator_aliases(self):
        self.assertEqual(operator_gate.key("DSB"), operator_gate.key("Danske Statsbaner"))
        self.assertEqual(operator_gate.key("DSB"), operator_gate.key("Danish State Railways"))
