import json
from unittest import TestCase
from unittest.mock import patch

from tools import replay, shortlist


class ShortlistTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = replay.page().split('id="recording">', 1)[1].split('</script>', 1)[0]

    def test_compare_like_for_like(self):
        report = shortlist.calculate(json.loads(self.raw))
        self.assertEqual((report["lines"], report["clear"]), (22, 9))
        expected = {
            "number": (6, 6, 0, ["a01", "c01", "m01"]),
            "keyword": (13, 8, 5, ["m01"]),
            "place": (10, 9, 1, []),
            "revised": (12, 9, 3, []),
            "simple": (12, 9, 3, []),
        }
        for key, counts in expected.items():
            row = report["totals"][key]
            self.assertEqual(tuple(row[f] for f in ("opened", "found", "other", "missed")), counts)
        cases = report["stations"]
        self.assertEqual(cases["maverick"]["places"]["m01"], {"term": "lewis courtyard", "lifts": ["966"]})
        self.assertEqual(cases["quincy-adams"]["places"]["q03"]["lifts"], ["806", "807"])
        self.assertEqual(cases["wonderland"]["places"], {})

    def test_must_match_source_at_the_selected_moment(self):
        for name in ("future", "draft", "rank", "heading", "place", "hold", "additional", "labels"):
            data = json.loads(self.raw)
            s = data["observations"]["maverick"][1]
            d = next(d for d in s["drafts"] if d["id"] == "m01")
            if name == "future":
                s["notices"][0]["modified"] = s["at"] + 1
            if name == "draft":
                d["text"] += " Lift."
            if name == "rank":
                d["retrieval"]["position"] += 1
            if name == "heading":
                s["notices"][1]["header"] = "Different entrance"
            if name == "place":
                d["matched"] = ["965"]
            if name == "hold":
                d["action"] = "unchanged"
            if name == "additional":
                s["additional_review"][0]["id"] = "m02"
            if name == "labels":
                data["research"]["impact"]["ambiguous"].remove("m05")
            with self.subTest(case=name), self.assertRaises(ValueError):
                shortlist.calculate(data)

    def test_clear_place_must_have_a_matching_heading(self):
        read = shortlist.read

        def changed(key):
            rows = read(key)
            if key == "advisories":
                for row in rows:
                    if row["lift"] == "966":
                        row["header"] = "No such place"
            return rows

        with patch.object(shortlist, "read", side_effect=changed):
            with self.assertRaisesRegex(ValueError, "unique source heading"):
                shortlist.calculate()

    def test_keyword_boundaries(self):
        for term in ("elevators", "LIFT", "Elevator", "lifts."):
            self.assertIsNotNone(shortlist.KEYWORD.search(term))
        for term in ("uplift", "forklift", "elevator2", "Lewis Courtyard"):
            self.assertIsNone(shortlist.KEYWORD.search(term))

    def test_reject_stale_counts_and_missing_exceptions(self):
        report = shortlist.calculate()
        text = (shortlist.ROOT / "docs/shortlist.md").read_text(encoding="utf-8")
        shortlist.check_report(report, text)
        for value in ("8 of 9", "a01, c01, m01", "10 | 9 of 9 | 1", "12 | 9 of 9 | 3"):
            with self.subTest(field=value), self.assertRaises(ValueError):
                shortlist.check_report(report, text.replace(value, "changed", 1))
