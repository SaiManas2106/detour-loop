from unittest import TestCase

from tools import number_search as n


class NumberComparisonTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = n.load()

    def test_numeric_fields_keep_lists_and_both_roles(self):
        self.assertEqual(n.fields("LIFTS No. １２, 13 and 14 or 15 / 16 & 17. Elevator #123"),
                         (["123"], ["12", "123", "13", "14", "15", "16", "17"]))
        self.assertEqual(n.fields("Bus 101. Lift: 0123. Elevator R1. Platform 555a. Lift 0123."),
                         (["101"], ["0123"]))
        self.assertEqual(n.fields("Lift 904 (upstairs) or 905"), (["904", "905"], ["904"]))
        self.assertEqual(n.fields(""), ([], []))
        self.assertEqual(n.roles(["831", "831"], ["831"])["overlap"], {"831"})

    def test_missing_or_changed_sources_stop_the_comparison(self):
        rows = n.audit.saved()[:1]
        with self.assertRaises(ValueError):
            n.record(rows, [(rows[0][0]["id"], rows[0][0]["modified"], "x", "y", "z")])
        records = n.audit.update.checked(n.DATA, n.LOCK)
        for part in ([], records[:2], records[1:2], [[*records[0][:2], [], [], [], ["123x"]]]):
            with self.assertRaises(ValueError):
                n.comparisons(rows, part)

    def test_the_contradiction_and_the_shared_miss(self):
        a, b = [r for r in self.cases if r["alert"] == 522207]
        self.assertEqual(b["at"] - a["at"], 88)
        for name in ("Three digits", "Equipment words", "Frozen reader"):
            self.assertEqual(a["methods"][name]["passenger"], {"830"})
            self.assertEqual(b["methods"][name]["overlap"], {"831"})
        self.assertFalse(b["methods"]["Exclude heading IDs"]["passenger"])
        shared = [r for r in self.cases if all(
            r["methods"][method] != r["truth"] for method in ("Equipment words", "Frozen reader"))]
        self.assertEqual(sorted(r["alert"] for r in shared), [551762, 552433, 552547])
        for r in shared:
            self.assertEqual(r["methods"]["Three digits"], r["truth"])
            for method in ("Equipment words", "Frozen reader"):
                self.assertEqual(r["truth"]["passenger"] - r["methods"][method]["passenger"], {"904"})

    def test_changing_the_unit_reverses_the_lead(self):
        expected = dict(versions=276, alerts=130, reader=270, rule=267, reader_all=124, rule_all=125,
                        swings=5, disagreement=9, reader_only=6, rule_only=3)
        report = n.REPORT.read_text(encoding="utf-8")
        self.assertEqual(n.check_report(self.cases, report), expected)
        for frag in ("270 vs 267", "124 vs 125", "267 of 276", "220 of 227", "9 revisions of 5"):
            with self.subTest(frag=frag), self.assertRaises(ValueError):
                n.check_report(self.cases, report.replace(frag, "stale"))
        for cases, counts in n.groups(self.cases):
            for name in n.METHODS:
                t = counts[name]
                self.assertEqual(t["both"]+t["rule_only"]+t["reader_only"]+t["neither"], len(cases))
                self.assertEqual(t["both"]+t["reader_only"], counts["Frozen reader"]["exact"])
                self.assertEqual(t["both"]+t["rule_only"], t["exact"])
        self.assertEqual(len(n.groups(self.cases)[1][0]), 227)
