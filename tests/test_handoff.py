import unittest

import audience_role
from tools import handoff_check as bench


class HandoffTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = bench.reader.load()

    def read(self, text):
        return bench.reader.predict(text, self.weights)

    def test_staff_is_not_a_passenger_except_for_an_escort(self):
        for cues, role in [(("crew", "action"), "staff"), (("freight", "action"), "goods"),
                           (("action", "escort", "crew"), "ride"),
                           (("action", "crew", "freight"), "other"),
                           (("action", "crew", "uncertain"), "other")]:
            self.assertEqual(role, audience_role.select(("bias", *cues)))

    def test_explicit_crew_change_and_offsets(self):
        text = "🚈\r\n Staff only: Take lift ０８. Then transfer to elevator 4.\r\nPassengers:\nTake lift 08."
        data = self.read(text)
        self.assertEqual(["08"], data["model"])
        self.assertEqual(text.rindex("08"), data["evidence"]["08"][0])
        self.assertEqual(["０８", "4"], [text[slice(*r["span"])] for r in data["staff"]])

    def test_worker_constraints_survive_a_negated_step(self):
        row = self.read("Staff only:\nDo not take lift 6.\nTake lift 7.")
        self.assertFalse(row["model"])
        self.assertEqual(["7"], [h["id"] for h in row["staff"]])

    def test_no_propagation_through_table_or_break(self):
        for separator in ("", "Wing B", "Date | Elevator"):
            src = self.read("Deliveries only:\nTake lift 5.\n" + separator + "\nTake lift 6.")
            self.assertEqual(["6"], src["model"])

    def test_ignore_unrelated_numbers_and_ambiguous_ranges(self):
        for text in ("승강기 7호기 탑승 가능 시간", "3~5호기 엘리베이터 탑승", "5.7호기 승강기 탑승",
                     "엘리베이터 8호기 탑승 시 주의사항", "엘리베이터 7호기 탑승하지 마세요.",
                     "請搭乘8號或9號電梯至10號。", "如果停電請搭乘1號或3號電梯。"):
            self.assertEqual([], self.read(text)["model"], text)

    def test_alternate_lists_and_multiple_stages(self):
        for text, expected in (("승강기 03호기 탑승 → 8층 이동 → 5호기 승강기 탑승", ["03", "5"]),
                               ("從2號升降機改搭4號或6號升降機。", ["4", "6"]),
                               ("화물은 승강기 7호기 탑승, 승객은 엘리베이터 8호기 탑승", ["8"])):
            self.assertEqual(expected, self.read(text)["model"])

    def test_same_id_is_not_permission_to_drop_an_escort(self):
        source = "With staff assistance:\nTake lift 6."
        draft = "Take lift 6."
        result = bench.reader.compare_draft(source, draft, self.read(source), self.read(draft))
        self.assertTrue(result["hold"])
        self.assertEqual(["6"], result["qualifier"]["omitted"])

    def test_named_alternative_support_and_uncertainty(self):
        text = "An alternative lift is available in the North Line shops which will take you to the exit."
        data = self.read(text)
        point, = data["access_points"]
        self.assertEqual("North Line shops", text[slice(*point["place"])])
        self.assertFalse(data["model"])
        self.assertFalse(self.read("Check whether an alternative lift is available at the Orchard entrance.").get("access_points"))

    def test_heading_closure_needs_the_same_lift(self):
        for detail in ("若電梯將停用。", "另一部電梯將停用。", "電梯並未停用。", "\n電梯將停用。"):
            self.assertFalse(self.read("17號電梯施工通知\n" + detail)["affected"], detail)
        self.assertEqual(["17"], [p["id"] for p in self.read("17號電梯施工通知\n電梯將停用。")["affected"]])

    def test_measure_each_control_including_roles(self):
        rows, results = bench.check.synthetic(bench.handoff_cases.cases, bench.VERSIONS)
        self.assertEqual(144, len(rows))
        bench.check.compare(rows, results)
        for key in ("current", "rules"):
            scores = bench.check.measure(rows, results[key])
            self.assertEqual([132, 0, 0, 12], [scores[k] for k in ("correct", "extra", "missed", "warnings")])
            for role in ("goods", "staff", "conditional"):
                self.assertEqual([24 if role == "conditional" else 48, 0, 0], scores[role])
            for row, obs in zip(rows, results[key], strict=True):
                self.assertEqual(set(row["expected"]), set(obs["recommendations"]))
                if row["family"] == "same":
                    self.assertGreater(next(iter(obs["recommendations"].values()))[0], obs["staff"][0]["span"][0])

    def test_earlier_field_labels_are_development_only(self):
        rows = bench.check.fresh(clauses=True)
        results = bench.audit.read("assistance-handoff-retest")
        self.assertEqual(bench.audit.read("assistance-clauses-results")["current"], results["before"])
        bench.check.compare(rows, results)
        current = bench.check.measure(rows, results["current"])
        self.assertEqual([23, 0, 0, 1], [current[k] for k in ("correct", "extra", "missed", "warnings")])
        self.assertEqual([7, 0, 0], current["conditional"])
        self.assertEqual([5, 0, 0], current["goods"])
        self.assertEqual([1, 0, 0], current["locations"])
