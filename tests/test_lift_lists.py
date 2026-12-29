import unittest

import assistance_review as reader
import lift_lists
import notice_demo
from tools import read_outage, regional_check


class LiftLists(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def read(self, text):
        return reader.predict(text, self.weights)

    def test_group_variations_and_offsets(self):
        for label in ("Lifts", "elevators"):
            for join in (" & ", ", ", " and ", "&"):
                for status in ("remain unavailable", "are closed", "out of service"):
                    text = f"🚉 {label} #07{join}#A9 {status}. Use lift 27."
                    result = self.read(text)
                    down = result["affected"]
                    self.assertEqual(["07", "A9"], [text[s:e] for s, e in (d["span"] for d in down)])
                    self.assertEqual(["27"], result["model"])
                    self.assertEqual([], reader.compare(result, ["27"])["affected"])
                    for key in ("07", "A9"):
                        self.assertEqual([key], reader.compare(result, [key])["affected"])

    def test_named_places_do_not_become_units(self):
        text = ("Elevators 08, 12, and B4 serving exit F (76th St) are inaccessible. "
                "Lift #06 at Green Bay Station, is out of service.")
        self.assertEqual(["08", "12", "B4", "06"], [code for code, _ in lift_lists.english(text)])

    def test_no_outage_inferred_from_weak_or_hypothetical_language(self):
        for text in ("If elevators 3 and 4 are unavailable, call us.", "Lifts 1 & 2 are not closed.",
                     "Use lifts 4 & 6 when lift 2 is unavailable.", "Lifts 5 & 9 are closed if it rains.",
                     "Lifts 4-6 and 9 unavailable.", "Lifts 3 or 5 unavailable.", "Are lifts 1 & 2 closed?",
                     "The exit near lifts 11 and 17 is closed.", "Lifts 3 & 4 at Lift 6 Station are closed.",
                     "Lifts 1 & 2 are closed only on Sundays.", "Lifts 1 & 2 are working. Exit 4 is closed."):
            self.assertEqual([], list(lift_lists.english(text)), text)

    def test_repeated_id_is_a_conflict(self):
        text = "Lifts 004 and 25 are unavailable. Use lift 25."
        outcome = self.read(text)
        self.assertEqual([dict(id="25", affected_spans=[[14, 16]],
                               recommendation_span=[text.rindex("25"), len(text)-1])], outcome["conflicts"])

    def test_shared_instruction_uses_existing_score_and_printed_offsets(self):
        text = "請改搭電梯２、０３、８號。"
        outcome = read_outage.read(text, "copy")
        self.assertEqual(["03", "2", "8"], outcome["recommended_ids"])
        self.assertEqual({"03": "2", "8": "2"}, outcome["shared_instruction_anchor"])
        self.assertEqual("０３", outcome["source_forms"]["03"])
        self.assertNotIn("03", outcome["candidates"])
        original = self.read(text)
        self.assertEqual("aligned", reader.compare_draft(text, text, original, original)["assignment"]["kind"])

    def test_restrictions_and_ranges_do_not_spread_a_positive(self):
        for text in ("請改搭電梯3、5號，僅限員工使用。", "請改搭電梯3、5號至9號。", "請勿改搭電梯3、5號。"):
            self.assertFalse(self.read(text)["model"], text)
        for text in ("電梯2、3號保養。", "請改搭電梯3、4樓。", "如果改搭電梯1、2號。", "請改搭電梯2、3、5。"):
            self.assertNotIn("grouped", self.read(text), text)

    def test_members_require_same_occurrence_and_evidence(self):
        text = "請改搭電梯3、4號。"
        for span in (None, [101, 102]):
            data = dict(model=["3"] if span else [], evidence={"3": span})
            lift_lists.extend(data, text, lambda *args: self.fail())
            self.assertNotIn("4", data["model"])

    def test_noun_after_numbers_retains_fullwidth_source(self):
        text = "請改搭２６、０８號電梯。"
        result = read_outage.read(text, "copy")
        self.assertEqual(["08", "26"], result["recommended_ids"])
        self.assertEqual({"08": "26"}, result["shared_instruction_anchor"])
        self.assertEqual({"26"}, set(result["noun_first_scores"]))
        self.assertEqual("２６", result["source_forms"]["26"])
        self.assertEqual("０８", result["source_forms"]["08"])

    def test_no_projection_across_conditions(self):
        for text in ("請勿改搭3、4號電梯。", "若停電，請改搭3、4號電梯。", "請改搭3、4號電梯，僅限員工使用。",
                     "請改搭3、4號電梯至6號。", "請改搭3、4號電梯？", "請改搭3、4號電梯暫停使用。"):
            self.assertFalse(self.read(text)["model"], text)

    def test_timed_restriction_can_conflict_with_recommendation(self):
        text = "7號電梯於施工期間暫停使用，請改搭5、7號電梯。"
        outcome = self.read(text)
        self.assertEqual(["5", "7"], outcome["model"])
        self.assertEqual([dict(id="7", affected_spans=[[0, 1]],
                               recommendation_span=[text.rindex("7"), text.rindex("7")+1])],
                         outcome["conflicts"])

    def test_limits_apply_to_the_named_equipment_only(self):
        text = "11、15號電梯暫停使用。請改搭電梯7、8號。"
        result = self.read(text)
        self.assertEqual({"11", "15"}, {item["id"] for item in result["affected"]})
        self.assertEqual(["7", "8"], result["model"])
        for text in ("若11、15號電梯暫停使用。", "3、5號電梯更新，施工期間出口暫停使用。",
                     "3、5號電梯更新及7號電梯施工，施工期間電梯將暫停使用。"):
            self.assertEqual([], self.read(text)["affected"], text)

    def test_equal_totals_do_not_conceal_swapped_misses(self):
        labels = [dict(id="a", expected=["2", "4"], affected=["5", "6"])]
        before = [dict(id="a", recommendations={"2": []}, warned=["6"])]
        after = [dict(id="a", recommendations={"4": []}, warned=["5"])]
        self.assertEqual([["a", "expected", "2"], ["a", "affected", "6"]],
                         regional_check.lost(labels, before, after))

    def test_editor_sees_conflict_instead_of_generic_referral(self):
        source = regional_check.prose_audit.read("assistance-regions-first")
        latest = regional_check.prose_audit.read("assistance-regions-retest")
        evidence = notice_demo.group_evidence(source, latest)
        entry = next(e for e in notice_demo.fixtures(groups=evidence) if e.get("proof") == evidence)
        self.assertEqual([2, 0], entry["proof"]["previous"])
        self.assertEqual([8, 0], entry["proof"]["revised"])
        self.assertEqual(3, entry["proof"]["controls"])
        text = entry["text"]
        for variant, blocked in zip(entry["drafts"], [["18"], ["14"], []], strict=True):
            draft = variant["text"]
            old = reader.compare_draft(text, draft, reader.predict_before_lists(text, self.weights),
                                       reader.predict_before_lists(draft, self.weights))
            self.assertEqual("manual", old["status"])
            now = variant["reading"]["prose"]
            self.assertEqual(blocked, now["blocked"])
            self.assertEqual("hold" if blocked else "manual", now["status"])
            self.assertTrue(now["hold"])

    def test_mismatched_editor_experiment_is_rejected(self):
        source = regional_check.prose_audit.read("assistance-regions-first")
        latest = regional_check.prose_audit.read("assistance-regions-retest")
        latest["results"][-1]["proposals"] = []
        with self.assertRaises(ValueError):
            notice_demo.group_evidence(source, latest)


if __name__ == "__main__":
    unittest.main()
