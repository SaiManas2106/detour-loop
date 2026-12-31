import json
from unittest import TestCase

from tools import interchange as check


class InterchangeTests(TestCase):
    def test_all_twenty_four_and_both_conflicts(self):
        results = check.verify()
        stats = results["total"]
        self.assertEqual((stats["n"], stats["expected"], stats["differ"]), (24, 14, 2))
        for method, expected in (("browser", (14, 0, 0, 24)), ("before", (13, 2, 1, 22)), ("current", (13, 2, 1, 22))):
            self.assertEqual(tuple(stats[method + "_" + suffix] for suffix in ("correct", "extra", "missed", "exact")),
                             expected)
        self.assertEqual([stats[k] for k in ("shared_extra", "shared_missed", "lost", "gained")], [0, 0, 0, 0])
        self.assertEqual(results["differences"], [("2607d", ["6"], ["3-13"]), ("2609b", [], ["2-13"])])
        self.assertEqual(results["paths"], dict(routes=4, excluded_links=10, browser_complete=4, browser_ordinary=0,
                                                before_complete=3, before_ordinary=2, current_complete=3,
                                                current_ordinary=2))

    def test_missing_repeated_or_mismatched_results_are_rejected(self):
        refs = check.paths()
        digest = next(iter(refs))
        source = json.loads((check.browser.DATA / "operators-retest.json").read_bytes())
        replay = json.loads((check.MATERIAL / "replay.json").read_bytes())
        for corrupt in ([], replay[digest][:1], [replay[digest][0], [["2", "2"], []]]):
            with self.assertRaises(ValueError):
                check.compare(source, {**replay, digest: corrupt}, refs)
        with self.assertRaises(ValueError):
            check.compare(source, replay, {**refs, digest: {**refs[digest], "original_id": "unseen"}})
        with self.assertRaises(ValueError):
            check.compare(source, replay, {digest: refs[digest]})

    def test_missing_link_does_not_disappear_behind_a_different_gain(self):
        refs = check.paths()
        source = json.loads((check.browser.DATA / "operators-retest.json").read_bytes())
        replay = json.loads((check.MATERIAL / "replay.json").read_bytes())
        key = next(k for k in refs if refs[k]["original_id"] == "2607d")
        observed = replay[key][1][0]
        replay[key][1][0] = sorted((set(observed) - {"4-13"}) | {"6"})
        counts = check.compare(source, replay, refs)
        self.assertEqual((counts["total"]["lost"], counts["total"]["gained"]), (1, 1))
        self.assertEqual(counts["paths"]["current_complete"], 2)
