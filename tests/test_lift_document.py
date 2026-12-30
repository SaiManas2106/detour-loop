import unittest

import assistance_review as reader
from tools import relation_field as field
from tools.relation_study import project


class DocumentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def parse(self, text):
        return reader.predict(text, self.weights)

    def test_adjacent_status_links_the_heading_subject_only(self):
        for suffix in ("will be closed", "is planned to be out of service after lift 6 opens"):
            text = f"Lift 33 (south concourse):\nThis lift {suffix}. Lift 6 may be used to reach all floors."
            result = self.parse(text)
            self.assertEqual([["6"], ["33"]], project(result))
            self.assertEqual("33", text[slice(*result["affected"][0]["span"])])
            self.assertEqual(suffix.startswith("is planned"), bool(result.get("planned_status")))
            self.assertFalse(result["conflicts"])
        for message in ("The door is closed.", "\nThis lift is closed.", "It is not closed."):
            self.assertFalse(self.parse("Lift 33:\n"+message)["affected"])

    def test_lists_and_status_cells_do_not_share_staff_rows(self):
        msg = "Use the following elevators:\nElevator 23 – North\nElevator 42 – Staff only\nElevator 12 – South"
        self.assertEqual(["12", "23"], self.parse(msg)["model"])
        rows = "Lift #25 | Closed\nLift #13 | Available to passengers\nLift #38 | Available to staff"
        self.assertEqual([["13"], ["25"]], project(self.parse(rows)))

    def test_q_and_a_is_not_an_asserted_outage(self):
        self.assertEqual([["08"], []], project(self.parse("Is lift 25 closed? Take lift 08 instead.")))
        self.assertEqual([[], ["38"]], project(self.parse("We have closed the #38 elevator for repairs.")))

    def test_access_scope_and_public_reset(self):
        for audience in ("Access is limited to contractors only.", "For emergencies only."):
            self.assertEqual(["18"], self.parse(audience+" Use lift #17.\nVisitors\nUse lift #18.")["model"])

    def test_retractions_are_span_specific(self):
        for id_ in ("17", "18"):
            t = f"Previous advice to use lift #17 was rescinded. Use lift #{id_} instead."
            row = self.parse(t)
            self.assertEqual([id_], row["model"])
            self.assertEqual(t.rindex(id_), row["evidence"][id_][0])

    def test_range_requires_equipment_and_exact_adjacent_pair(self):
        t = "♿ ＥＶ５～６号機をご利用ください。"
        r = self.parse(t)
        self.assertEqual(["5", "6"], r["model"])
        self.assertEqual(["５", "６"], [t[slice(*r["evidence"][v])] for v in r["model"]])
        for bad in ("充電用ＥＶ５～６号機をご利用ください。", "ＥＶ５～９号機をご利用ください。", "ＥＶ５～６号機は使用できません。"):
            self.assertFalse(self.parse(bad)["model"])

    def test_only_the_instruction_locates_the_substitute(self):
        source = "Go toward the pedestrian bridge. Take the lift by the pedestrian bridge."
        pos = self.parse(source)["access_points"][0]["place"]
        self.assertEqual(source.rindex("pedestrian bridge"), pos[0])
        for t in ("Do not use the adjacent elevator.", "Use the adjacent lift for goods only.",
                  "If you use the adjacent lift, ask at reception.", "Lift near a pedestrian bridge."):
            self.assertFalse(self.parse(t).get("access_points"))

    def test_target_requires_recall_and_coverage(self):
        row = dict(current_correct=19, current_extra=1, current_missed=2, before_correct=19, lost=0)
        self.assertEqual("meets sample target", field.decision(row))
        for changes in (dict(lost=1), dict(before_correct=20), dict(current_extra=2)):
            self.assertEqual("miss", field.decision({**row, **changes}))
        self.assertEqual("insufficient evidence", field.decision({**row, "current_correct": 0, "current_extra": 0}))
