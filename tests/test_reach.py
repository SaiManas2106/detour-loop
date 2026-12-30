import copy
import json
import unittest
from collections import Counter

from tools import reach


class ReachTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = reach.catalog()
        cls.report = json.loads(reach.OUT.read_bytes())
        cls.panel = reach.public()
        cls.rows = cls.panel["rows"]

    def test_cohort_has_16_rounds_and_all_language_sources(self):
        self.assertEqual(len(self.rows), 268)
        self.assertEqual(len({r["key"].partition("/")[0] for r in self.rows}), 16)
        self.assertEqual(len({c["fingerprint"] for c in self.catalog.values()}), 268)
        self.assertEqual(Counter(r["source"] for r in self.rows),
                         {"direct": 256, "indexed": 9, "reprint": 3})
        self.assertEqual({r["lang"] for r in self.rows}, reach.LANGUAGES.keys())
        self.assertEqual(set(reach.FEATURES), reach.LANGUAGES.keys())
        self.assertEqual(len(reach.FEATURES), 13)
        self.assertNotEqual(self.catalog["advice/utrecht"]["agency"],
                            self.catalog["multilingual/utrecht"]["agency"])

    def test_original_and_current_readings_remain_distinct(self):
        scores = self.panel["comparison"]
        self.assertEqual(scores["whole"], {"same_correct": 127, "lost": 1,
                                           "gained": 99, "still_wrong": 41})
        for name, gain, loss, hits, misses, extra in [
                ("passenger", 7, 0, 33, 10, 1),
                ("closed", 18, 0, 61, 31, 0),
                ("condition", 88, 2, 132, 30, 3)]:
            s = scores[name]
            self.assertEqual([s[k] for k in ("gained", "lost", "found", "missed", "extra")],
                             [gain, loss, hits, misses, extra])

    def test_incomplete_answer_can_lose_a_correct_id(self):
        r = next(r for r in self.rows if r["key"] == "ranges/alesia")
        one = reach.score([r], "passenger")
        self.assertEqual((one["still_wrong"], one["dropped"]), (1, 1))
        self.assertEqual(self.panel["comparison"]["passenger"]["dropped"], 1)

    def test_operator_subset_has_no_positive_numbered_substitutes(self):
        rows = [r for r in self.rows if r["kind"] == "operator-outage"]
        self.assertEqual(len(rows), 8)
        self.assertEqual(reach.score(rows, "passenger")["positive_rows"], 0)
        self.assertEqual(reach.score(rows, "closed")["missed"], 19)

    def test_refuse_changed_catalog_missing_row_and_raw_text(self):
        for kind in ("digest", "missing", "unknown", "extra", "text", "condition"):
            report = copy.deepcopy(self.report)
            rows = report["readings"]
            k = next(iter(rows))
            if kind == "digest":
                report["catalog"] = "0" * 64
            elif kind == "missing":
                del rows[k]
            elif kind == "unknown":
                rows["other"] = rows.pop(k)
            elif kind == "extra":
                report["raw"] = "do not publish"
            elif kind == "text":
                rows[k][0] = ["A passage from the source"]
            else:
                rows[k][2] = 1
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                reach.join(self.catalog, report)

    def test_public_allowlist(self):
        for r in self.rows:
            self.assertEqual(set(r), {"key", "now", "lang", "source", "kind", "agency",
                                      "topic", "line", "reference", "first"})
        self.assertNotIn("field-2026", json.dumps(self.panel))
