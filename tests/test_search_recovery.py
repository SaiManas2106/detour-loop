from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from tools import search_recovery as recovery


class RecoveryTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trace = recovery.desk.read("sprite-trace.json")
        cls.public, cls.current = recovery.recording(cls.trace)

    def test_all_ranks_and_current_review_tokens_survive_retries(self):
        # Even with credentials present the exercise may only read local data.
        with patch.object(recovery.desk.gateway, "search", side_effect=AssertionError("real connector")) as live:
            result = recovery.run(self.trace, self.public)
            live.assert_not_called()
        self.assertEqual((result["observations"], result["ranked"], result["searches"]), (20, 62, 11))
        for mode in ("empty", "unavailable"):
            fault = result[mode]
            self.assertEqual((fault["attempts"], fault["recovered"], fault["stale"], fault["cache"]),
                             (14, 11, 11, 11))
            self.assertEqual(fault["sustained"]["missed"], ["a04", "m05"])
            self.assertEqual(fault["sustained"]["strict_misses"], [])
        self.assertEqual(recovery.report(result), recovery.REPORT.read_text(encoding="utf-8"))

    def test_tampering_outside_maverick_fails_before_the_drill(self):
        changed = deepcopy(self.public)
        third = changed["assembly"][1]
        hit = next(d["retrieval"] for d in third["drafts"] if d["retrieval"])
        hit["ranks"]["semantic"] = 155
        with self.assertRaisesRegex(ValueError, "Demo evidence"):
            recovery.run(self.trace, changed)
        with self.assertRaisesRegex(ValueError, "Demo evidence"):
            recovery.run(self.trace, {**self.public, "chinatown": self.public["chinatown"][:-1]})

    def test_no_lost_holds_fabricated_ranks_or_carried_marks(self):
        loop = self.current[1]
        self.assertEqual(loop["status"], "loop")
        failed = dict(deepcopy(loop), connector="unavailable", method="", additional_review=[], version="local")
        for d in failed["drafts"]:
            d["retrieval"] = None
        recovery.check_failure(failed, loop, "unavailable")
        for key, value in (("checked", True), ("version", loop["version"]),
                           ("additional_review", loop["additional_review"]), ("conflicts", [])):
            with self.subTest(field=key), self.assertRaises(ValueError):
                recovery.check_failure({**failed, key: value}, loop, "unavailable")
        for key, value in (("action", "unchanged"), ("retrieval", {"position": 1})):
            changed = deepcopy(failed)
            next(d for d in changed["drafts"] if d["action"] == "hold")[key] = value
            with self.assertRaises(ValueError):
                recovery.check_failure(changed, loop, "unavailable")

    def test_missing_case_cannot_reduce_the_denominator(self):
        impact = recovery.desk.read("impact.json")
        with self.assertRaisesRegex(ValueError, "Incomplete conflict"):
            recovery.summarize(self.current[2:], impact)
        with self.assertRaisesRegex(ValueError, "Repeated comparison"):
            recovery.summarize([*self.current, self.current[1]], impact)
