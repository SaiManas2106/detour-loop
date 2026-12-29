import unittest
from copy import deepcopy

import assistance_review as reader
import notice_demo
from tools import qualifier_check as bench
from tools import omission_check


class Qualifications(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def read(self, text):
        return reader.predict(text, self.weights)

    def test_qualifier_reaches_the_review_desk(self):
        source = dict(notice_demo.EXAMPLES)["Same lift, missing condition"]
        report = notice_demo.inspect(source, source.partition(" only if")[0] + ".")
        self.assertEqual(["27"], report["prose"]["qualifier"]["omitted"])
        self.assertEqual(["27"], report["qualified"][0]["ids"])
        self.assertEqual(["08"], report["affected"])
        self.assertIn("only if", source[slice(*report["qualified"][0]["span"])])
        report = notice_demo.inspect("Lift 02 will be available for levels 3-5.", lift_ids="02")
        self.assertEqual("02", report["availability"][0]["id"])
        self.assertTrue(report["copied"]["hold"])
        report = notice_demo.inspect("Lift 04 is closed only when staff request it.")
        self.assertTrue(report["status_limits"])
        self.assertFalse(report["affected"])

    def test_instruction_and_premise_are_not_interchangeable(self):
        for text in ("If you use elevator 53, call the desk.",
                     "When you use lift 53, have your key ready.",
                     "When is it safe to use elevator 53?",
                     "Only staff may use lift 53.",
                     "If the door is shut, do not use elevator 53.",
                     "If the door is shut, you may use lift 53 to 55."):
            self.assertFalse(self.read(text)["model"], text)

    def test_condition_follows_the_right_lift(self):
        text = "Lift 20 is offline. Use lift 04 if the north entry is open."
        source = self.read(text)
        self.assertEqual(["04"], source["model"])
        self.assertEqual(["20"], [r["id"] for r in source["affected"]])
        self.assertEqual("Use lift 04 if the north entry is open", text[slice(*source["condition_spans"][0])])
        self.assertTrue(reader.compare(source, ["04"])["hold"])
        for draft, omitted in (("Use lift 04.", ["04"]), (text, []),
                               ("Use lift 04. If the gate opens, use lift 55.", ["04"])):
            result = reader.compare_draft(text, draft, source, self.read(draft))
            self.assertEqual(omitted, result["qualifier"]["omitted"])
            self.assertTrue(result["hold"])
            self.assertEqual(draft != text, result["qualifier"]["different"])
            if omitted:
                self.assertNotEqual("same", result["status"])
        draft = "Take lift 20."
        self.assertEqual(["20"], reader.compare_draft(text, draft, source, self.read(draft))["blocked"])

    def test_conditional_review_does_not_mask_an_assignment_swap(self):
        s = "If exiting the train, take lift 08 down, then lift 19 to the street."
        d = s.replace("08 down", "19 down").replace("19 to", "08 to")
        original = self.read(s)
        swap = reader.compare_draft(s, d, original, self.read(d))
        self.assertEqual("changed", swap["status"])
        self.assertTrue(swap["hold"])
        self.assertTrue(reader.compare(original, ["08", "19"])["hold"])
        same = reader.compare_draft(s, s, original, original)
        self.assertTrue(same["hold"])
        self.assertEqual("same", same["status"])
        a = "Use lift 71 only if a staff member is present."
        b = a.replace("a staff member", "a visitor")
        different = reader.compare_draft(a, b, self.read(a), self.read(b))
        self.assertEqual("manual", different["status"])
        self.assertTrue(different["qualifier"]["different"])

    def test_no_false_outage_from_following_qualifier(self):
        for cue in ("only when", "only if", "unless", "if"):
            s = f"Lift 33 is out of service {cue} work is underway."
            data = self.read(s)
            self.assertEqual([], data["affected"])
            decision = reader.compare(data, ["33"])
            self.assertTrue(decision["hold"])
            self.assertFalse(decision["affected"])
        other = self.read("Lift 17 is offline, use lift 15 only if the gate is open.")
        self.assertEqual(["17"], [r["id"] for r in other["affected"]])

    def test_keep_separate_closure_and_conflict(self):
        data = self.read("Lift 26 is closed. Lift 26 is closed only if repairs start. Use lift 26.")
        self.assertEqual(1, len(data["affected"]))
        self.assertEqual([data["affected"][0]["span"]], data["conflicts"][0]["affected_spans"])

    def test_parenthetical_alias_does_not_create_two_options(self):
        s = "If you need space, you can use lift 42 (L42)."
        data = self.read(s)
        self.assertEqual(["L42"], data["model"])
        self.assertEqual(["L42"], data["qualified"][0]["ids"])
        self.assertEqual("L42", s[slice(*data["evidence"]["L42"])])

    def test_pair_requires_a_shared_subject(self):
        for s in ("If lifts No. 17 and No. 22 are offline, call the desk.",
                  "Lifts No. 17 and No. 22 may both be offline.",
                  "Lifts No. 17 and No. 22 or the stairs are closed.",
                  "Lift 18 or lift 27 is offline.",
                  "Lift 07 will not be offline.",
                  "Lift 04 is not available only if testing begins.",
                  "Lifts 07–09 will be offline.", "Are lifts No. 17 and No. 22 offline?",
                  "請勿改搭12號及24號電梯，該兩部電梯並未暫停使用。",
                  "因12號及24號電梯更新，另兩部電梯將暫停使用。"):
            self.assertFalse(self.read(s)["affected"], s)

    def test_offsets_and_scope_survive_non_ascii_and_zeroes(self):
        text = "🚉 Lifts No. ０２ and No. ５６ are offline. Lift ０７ will be available for levels 3-5."
        result = self.read(text)
        self.assertEqual(["02", "56"], [r["id"] for r in result["affected"]])
        self.assertEqual(["０２", "５６"], [text[slice(*r["span"])] for r in result["affected"]])
        available, = result["availability"]
        self.assertEqual("07", available["id"])
        self.assertEqual("０７", text[slice(*available["span"])])
        self.assertFalse(result["model"])
        self.assertTrue(reader.compare(result, ["07"])["hold"])

    def test_earlier_real_examples_are_retests(self):
        rows = bench.development()
        record = bench.audit.read("assistance-qualifiers-retest")
        bench.compare(rows, record["before"], record["current"])
        for version, warnings, holds in (("before", 0, 0), ("current", 5, 1)):
            counts = bench.measure(rows, record[version])
            self.assertEqual((2, 0, warnings, 0), tuple(counts[k] for k in (
                "correct", "extra", "warnings", "extra_affected")))
            self.assertEqual(holds, counts["conditional"][0])
            self.assertEqual(holds, counts["available"][0])

    def test_invented_regressions_separate_by_task(self):
        rows = list(bench.cases())
        texts = {r["id"]: r["text"] for r in rows}
        result = bench.measure(rows, bench.evaluate(rows, texts, reader.predict))
        self.assertEqual((240, 112, 128), (result["n"], result["correct"], result["warnings"]))
        self.assertEqual([64, 0, 0], result["conditional"])
        self.assertEqual([16, 0, 0], result["available"])
        for k in ("extra", "missed", "unflagged", "extra_affected", "control_warnings"):
            self.assertEqual(0, result[k])

    def test_follow_up_keeps_all_errors_and_an_empty_operator_denominator(self):
        labels = bench.fresh()
        results = bench.audit.read("assistance-qualification-results")
        self.assertEqual(12, len(labels))
        bench.compare(labels, results["before"], results["current"])
        for version, warnings, holds in (("before", 2, 0), ("current", 3, 1)):
            report = bench.measure(labels, results[version])
            self.assertEqual((1, 1, 2, warnings, 0), tuple(report[k] for k in (
                "correct", "extra", "missed", "warnings", "extra_affected")))
            self.assertEqual([holds, 0, 3 - holds], report["conditional"])
            fresh = [(r, o) for r, o in zip(labels, results[version], strict=True) if not r["review"]]
            self.assertEqual(["newbridge"], [r["id"] for r, _ in fresh])
            stats = bench.regional.measure(fresh)
            self.assertIsNone(stats["precision"])
            self.assertIsNone(stats["recall"])

    def test_exact_copies_and_omissions_are_separate(self):
        cases = bench.audit.read("assistance-omissions")
        counts = omission_check.verify(cases)
        self.assertEqual(dict(sources=3, caught=1, false_alarm=0), counts["follow-up", "current"])
        self.assertEqual(0, counts["follow-up", "before"]["caught"])
        self.assertEqual(dict(sources=1, caught=1, false_alarm=0), counts["development", "current"])
        broken = deepcopy(cases)
        broken[0]["current"]["cut"]["omitted"] = ["999"]
        with self.assertRaises(ValueError):
            omission_check.verify(broken)
        with self.assertRaises(ValueError):
            omission_check.verify(cases[1:])

    def test_familiar_boston_source_links_are_preserved(self):
        for result in omission_check.boston().values():
            self.assertEqual((132, 188, 132, 0, 0, 0), tuple(result[k] for k in (
                "n", "correct", "warnings", "extra", "missed", "control_warnings")))
