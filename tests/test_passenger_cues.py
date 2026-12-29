import unittest

import notice_demo
from tools import read_outage
from review_workload import workload


class PassengerCueTest(unittest.TestCase):
    def test_literal_passenger_mention_is_not_a_condition(self):
        for text, exact in (("♿ Passenger assistance desk.", "Passenger assistance"),
                            ("Una sala per persone con mobilità ridotta.", "mobilità ridotta"),
                            ("Er is ruimte voor een rolstoel.", "rolstoel")):
            with self.subTest(text=text):
                notice = notice_demo.inspect(text)
                self.assertEqual(text[slice(*notice["passenger_cue"])], exact)
                self.assertEqual(notice["conditions"], [])
                self.assertEqual(notice["suggested"], [])
                self.assertEqual(read_outage.read(text, "copy")["passenger_cue"], notice["passenger_cue"])

    def test_no_duplicate_cues_or_decision_change(self):
        for text in ("Contact us at least 24 hours in advance for wheelchair assistance.",
                     "The station has ten platforms."):
            self.assertIsNone(notice_demo.inspect(text)["passenger_cue"])
            self.assertNotIn("passenger_cue", read_outage.read(text, "copy"))
        out = notice_demo.inspect("Wheelchairs on board. Do not use lift 12. Take lift 08.")
        self.assertEqual(out["suggested"], ["08"])
        self.assertIn("12", [r["id"] for r in out["marks"] if r["role"] == "warning"])

    def test_count_only_new_requests_and_reject_duplicate_work(self):
        rows = [dict(id=str(n), condition=n < 2) for n in range(3)]
        predictions = [dict(id=r["id"], conditions=[[0, 7]] if i == 0 else [], held=i == 0)
                       for i, r in enumerate(rows)]
        report = dict(scores=dict(before=predictions, current=predictions),
                      keywords={r["id"]: True for r in rows}, cues={"0": None, "1": [3, 10], "2": [1, 5]})
        w = workload(rows, report)
        self.assertEqual(w["additional"], dict(referred=2, caught=1, extra=1, leave_one=[0, 1]))
        self.assertEqual(w["methods"]["current"]["caught"], 1)
        self.assertEqual(w["methods"]["combined"]["caught"], 2)
        report["cues"]["0"] = [0, 4]
        with self.assertRaises(ValueError):
            workload(rows, report)
