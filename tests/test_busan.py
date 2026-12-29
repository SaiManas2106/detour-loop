from dataclasses import replace
import json
import unittest

from detour_steps import Step, read_steps, dependencies, check_pair, scenario
from tools.busan import counts, development, pattern, audit_pairs, REPORT, verify
from tools import busan_integrity


class BusanTest(unittest.TestCase):
    def setUp(self):
        self.a = Step(1, "7", "20", "Example", "3", "A", ("hall", "G", "1", "street", "G", "2"), "5호기 이용")
        self.b = replace(self.a, row=2, failed="5", equipment="B", steps="3호기 이용")

    def test_literal_offsets_and_exclusions(self):
        s = "🚈 2호선 ０７호기 이용 또는 9호기 이용"
        result = read_steps(s)
        self.assertEqual(["07", "9"], [m["id"] for m in result["mentions"]])
        self.assertEqual("０７", s[slice(*result["mentions"][0]["span"])])
        self.assertTrue(result["elevator_review"])
        self.assertIsNone(result["direct"])
        for t in ("10호기 이용 금지", "9호기 이용, 열차 이용", "4호기 이용 (역무원 문의)",
                  "3~6호기 이용", "2호기 이용 대신 1호기 이용", "대체 경로 없음", "8호선 이용"):
            self.assertFalse(read_steps(t)["elevator_review"], t)
        self.assertIsNone(read_steps("휠체어리프트 2호기 이용")["direct"])
        self.assertEqual("3", read_steps("3호기 이용")["direct"])

    def test_directed_reciprocal_pair(self):
        edges, rejects, pairs = dependencies([self.b, self.a])
        self.assertEqual({1: 2, 2: 1}, edges)
        self.assertEqual([], rejects)
        self.assertEqual({("A", "B"): [(self.a, self.b)]}, pairs)
        audit_pairs([self.b, self.a], pairs)
        for down in ([], ["A"], ["B"], ["A", "B"]):
            result = check_pair("A", "B", down)
            self.assertEqual(len(down) == 2, result["cycle"])
            self.assertEqual(["A", "B"] if len(down) == 2 else [], result["hold"])
            self.assertEqual(len(down), len(result["instructions"]))
        with self.assertRaises(ValueError):
            check_pair("A", "B", ["X"])

    def test_no_join_across_stations_paths_ambiguous_units_or_alternatives(self):
        for changed in (dict(station="22"), dict(line="8"), dict(equipment="A"), dict(failed="99"),
                        dict(steps="3호기 이용 또는 6호기 이용"), dict(steps="대체 경로 없음"),
                        dict(journey=tuple(reversed(self.b.journey))), dict(steps="5호기 이용")):
            self.assertFalse(dependencies([self.a, replace(self.b, **changed)])[2])
        for duplicate in (replace(self.b, row=3), replace(self.b, row=3, equipment="C")):
            self.assertFalse(dependencies([self.a, self.b, duplicate])[2])

    def test_physical_pair_is_counted_once_for_both_directions(self):
        back = tuple(reversed(self.a.journey))
        records = [self.a, self.b, replace(self.a, journey=back, row=3), replace(self.b, journey=back, row=4)]
        pairs = dependencies(records)[2]
        self.assertEqual([2], [len(v) for v in pairs.values()])
        audit_pairs(records, pairs)

    def test_split_templates_and_absent_denominators(self):
        self.assertTrue(development("다대포해수욕장"))
        self.assertEqual(pattern("2호기 이용"), pattern("４호기 이용."))
        self.assertIsNone(counts([(set(), set())])["recall"])
        self.assertIsNone(counts([({"1"}, set())])["precision"])

    def test_published_results_and_all_review_outcomes(self):
        report = json.loads(REPORT.read_bytes())
        verify(report)
        integrity = json.loads(busan_integrity.PATH.read_bytes())
        busan_integrity.check(integrity, report)
        self.assertEqual((2, 4, 1, 12), tuple(len(integrity[key]) for key in
                         ("review_pairs", "relaxed_name", "relaxed_station", "unresolved")))
        actual = scenario(report)
        self.assertEqual((932, 74, 84), (actual["rows"], actual["stations"], len(actual["pairs"])))
        self.assertEqual(168, sum(len(p["directions"]) for p in actual["pairs"]))
        for pair in actual["pairs"]:
            self.assertEqual([[], pair["equipment"], []], [s["hold"] for s in pair["outcomes"]])
            self.assertEqual([False, True, False], [s["cycle"] for s in pair["outcomes"]])
            for item in pair["directions"]:
                self.assertEqual(2, len(item["rows"]))
                self.assertTrue(all(1 <= i <= actual["rows"] for i in item["rows"]))
