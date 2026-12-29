import unittest

from tools.roles_check import VERSIONS, audit, check, reader, role_cases


class LiftRoleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def read(self, text):
        return reader.predict(text, self.weights)

    def test_scoped_delivery_and_worker_roles_prevent_passenger_advice(self):
        for heading, key in (("Staff only lifts", "staff"), ("Deliveries:", "goods")):
            source = self.read(heading + "\nUse lift 07.")
            self.assertEqual([], source["model"])
            self.assertEqual(["07"], [i["id"] for i in source[key]])
            self.assertIn("07", self.read(heading + "\n\nUse lift 07.")["model"])

    def test_two_distinct_occurrences_of_one_lift(self):
        text = "Use lift 05. Contractors may only use service lift 05."
        result = self.read(text)
        self.assertEqual(["05"], result["model"])
        self.assertLess(result["evidence"]["05"][0], result["staff"][0]["span"][0])
        decision = reader.compare_draft(text, "Use lift 05.", result, self.read("Use lift 05."))
        self.assertTrue(decision["hold"])
        self.assertEqual(["05"], decision["staff"])

    def test_preserve_parenthesized_alias_and_distinct_building(self):
        src = "If you need access, use lift 21 (L21) in the West Wing."
        dst = src.replace("West", "East")
        a, b = self.read(src), self.read(dst)
        self.assertEqual(["L21"], a["model"])
        self.assertEqual("west wing", a["access_points"][0]["key"])
        self.assertTrue(reader.compare_draft(src, dst, a, b)["hold"])

    def test_multilingual_ranges_and_agency_specific_ids(self):
        src = "🚇 搬入用エレベーター（F-０７号機）を使用してください。"
        data = self.read(src)
        self.assertFalse(data["model"])
        self.assertEqual("F-０７", src[slice(*data["goods"][0]["span"])])
        self.assertFalse(self.read("荷物用エレベーター３～６号機をご利用ください。")["model"])
        self.assertFalse(self.read("请勿搭乘3号直梯。")["model"])
        self.assertFalse(self.read("승강기 7호기를 이용하지 마십시오.")["model"])

    def test_same_id_closure_still_conflicts_with_instruction(self):
        data = self.read("정지대상: 승강기 08호기\n승강기 08호기를 이용해 주세요.")
        self.assertEqual(["08"], [r["id"] for r in data["conflicts"]])

    def test_rotated_controls_count_the_unresolved_alias_as_an_exact_error(self):
        rows, results = check.synthetic(role_cases.cases, VERSIONS)
        check.compare(rows, results)
        self.assertEqual(120, len(rows))
        for name, scores in results.items():
            m = check.measure(rows, scores)
            self.assertEqual([20, 28, 24] if name == "before" else [40, 4, 4],
                             [m[k] for k in ("correct", "extra", "missed")])
        self.assertEqual([20, 0, 0], m["goods"])
        self.assertEqual([12, 0, 0], m["staff"])
        self.assertEqual([20, 0, 0], m["conditional"])
        self.assertEqual([16, 0, 0], m["locations"])
        self.assertEqual(20, m["warnings"])

    def test_prior_readings_and_failures_preserved(self):
        old = audit.read("assistance-layout-results")
        new = audit.read("assistance-roles-retest")
        self.assertEqual(old["current"], new["before"])
        rows = check.fresh(layout=True)
        check.compare(rows, new)
        m = check.measure(rows, new["current"])
        self.assertEqual([11, 1, 1, 6, 2],
                         [m[k] for k in ("correct", "extra", "missed", "warnings", "unflagged")])

    def test_followup_does_not_count_prior_publishers_or_escalators_as_rail_lifts(self):
        labels = check.fresh(roles=True)
        results = audit.read("assistance-roles-results")
        self.assertFalse(any(r["section"] == "new" for r in labels))
        keep = [i for i, r in enumerate(labels) if r["section"] not in ("prior", "related")]
        self.assertEqual(17, len(keep))
        self.assertEqual({"hotta", "education"}, {r["id"] for r in labels if r["section"] == "prior"})
        self.assertEqual(5, sum(len(r["expected"]) for r in labels if r["section"] == "escalator-outage"))
        check.compare(labels, results)
        for readings in results.values():
            m = check.measure([labels[i] for i in keep], [readings[i] for i in keep])
            self.assertEqual([1, 2, 17], [m[key] for key in ("correct", "extra", "missed")])
            self.assertEqual([2, 0, 2], m["goods"])
            self.assertEqual([0, 0, 6], m["conditional"])
            self.assertEqual([1, 0, 1], m["locations"])
