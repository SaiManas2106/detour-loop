import unittest

import assistance_review as reader
import copy_reader
import notice_demo
from tools import access_check as check


class AccessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def read(self, text):
        return reader.predict(text, self.weights)

    def compare(self, a, b):
        result = reader.compare_draft(a, b, self.read(a), self.read(b))
        self.assertTrue(result["hold"])
        return result

    def test_numeric_segments_and_prefixes(self):
        text = "Lifts 6-001 and 6-002 in Hall A (HA) are offline. Use lift B-07."
        src = self.read(text)
        self.assertEqual(["6-001", "6-002"], [h["id"] for h in src["affected"]])
        self.assertEqual(["B07"], src["model"])
        self.assertEqual("B-07", text[slice(*src["evidence"]["B07"])])
        self.assertEqual(["6-001", "B07", "12"], copy_reader.parse_ids("6-001, b-07, ⑫"))
        self.assertEqual(["6-002"], self.compare(text, "Use lift 6-002.")["blocked"])
        for entry in ("3–5", "1 - 4", "A--1", "3-4-5", "1:03"):
            with self.assertRaises(ValueError):
                copy_reader.parse_ids(entry)

    def test_availability_and_instruction_can_coexist(self):
        t = "As an alternative, lift 7-02 will be available to reach the hall."
        src = self.read(t)
        self.assertEqual([], src["model"])
        self.assertEqual(["7-02"], [h["id"] for h in src["availability"]])
        self.assertTrue(reader.compare(src, ["7-02"])["hold"])
        self.assertEqual(["7-02"], self.read(t + " Use lift 7-02.")["model"])

    def test_heading_switch_not_just_set_difference(self):
        a = "Visitors with luggage: Use lift ④.\nVisitors needing assistance: Please use lift ⑲."
        b = a.translate(str.maketrans("④⑲", "⑲④"))
        d = self.compare(a, b)
        self.assertEqual("changed", d["status"])
        self.assertEqual(d["source"], d["draft"])
        self.assertEqual([("19", "4"), ("4", "19")], [(r["source"], r["draft"]) for r in d["audiences"]])
        self.assertNotIn("audiences", self.compare(a, "\n".join(reversed(a.splitlines()))))
        self.assertEqual(["19", "4"], self.compare(a, "Use lift ④. Please use lift ⑲.")["qualifier"]["omitted"])

    def test_keep_only_location_spans_and_no_equipment(self):
        t = "🚆 If you need assistance, use the lift at platforms 4A and 5B and walk to platform 7."
        src = self.read(t)
        self.assertFalse(src["model"] or src["affected"])
        self.assertTrue(reader.compare(src, [])["hold"])
        point, = src["access_points"]
        self.assertEqual("platforms 4A and 5B", t[slice(*point["place"])])
        self.assertEqual("changed", self.compare(t, t.replace("5B", "6C"))["status"])
        self.assertEqual(["platforms 4a and 5b"], self.compare(t, t.split(", ")[1])["places"]["omitted"])
        self.assertEqual([], self.compare(t, t)["places"]["omitted"])

    def test_negated_locations_hypotheses_and_ranges(self):
        for t in ("If you can use the lift at platform 2, call ahead.",
                  "Only staff may use the lift at exit A.", "Passengers should not use the lift at the west entrance.",
                  "Use lift 3-06 in emergencies only.", "Take elevator 4-5 to 4-7.",
                  "Elevator 7-02 is closed only when staff are present.", "Lifts 6-9 are closed.",
                  "If elevators 7-01 and 8-03 are unavailable, call staff.", "Do not use lift ⑪."):
            with self.subTest(t=t):
                src = self.read(t)
                self.assertFalse(src["model"] or src["affected"] or src.get("access_points"))

    def test_conflict_on_compound_id(self):
        d = self.read("Elevator 3-07 is unavailable. Use elevator 3-07.")
        self.assertEqual(["3-07"], [c["id"] for c in d["conflicts"]])

    def test_controlled_scores(self):
        rows, results = check.synthetic()
        self.assertEqual(180, len(set(r["text"] for r in rows)))
        check.previous.compare(rows, results["before"], results["current"])
        scores = check.measure(rows, results["current"])
        self.assertEqual([60, 54, 0, 0, 0, 0, 0], [scores[k] for k in (
            "correct", "warnings", "extra", "missed", "unflagged", "extra_affected", "control_warnings")])
        self.assertEqual([42, 0, 0], scores["conditional"])
        self.assertEqual([30, 0, 0], scores["locations"])
        self.assertEqual([6, 0, 0], scores["available"])

    def test_exact_marks_win_over_sentence_highlighting(self):
        examples = dict(notice_demo.EXAMPLES)
        a = examples["Where is the alternative lift?"]
        report = notice_demo.inspect(a, a.replace("platforms 4A to 4B", "platform 6"))
        self.assertEqual(["platform 6"], report["prose"]["places"]["draft_print"])
        self.assertEqual(["7-01", "7-02", "platforms 4A to 4B"],
                         [a[slice(*r["span"])] for r in report["marks"]])
        b = examples["Same lifts, different passengers"]
        self.assertEqual(["①", "⑫"], [b[slice(*r["span"])] for r in notice_demo.inspect(b)["marks"]])

    def test_retest_and_omissions(self):
        rows = check.earlier()
        results = check.audit.read("assistance-access-retest")
        check.previous.compare(rows, results["before"], results["current"])
        scores = check.measure(rows, results["current"])
        self.assertEqual([3, 7, 0, 0], [scores[k] for k in ("correct", "warnings", "extra", "missed")])
        omissions = check.audit.read("assistance-access-omissions")
        self.assertEqual(set(check.omission_check.CUTS), {r["id"] for r in omissions})
        for item in omissions:
            self.assertTrue(item["current_cut"]["detected"])
            self.assertFalse(item["current_copy"]["places"] or item["current_copy"]["ids"])

    def test_new_operator_controls_and_independent_transfer_errors(self):
        rows = check.fresh()
        results = check.audit.read("assistance-access-results")
        self.assertEqual(15, len(rows))
        check.previous.compare(rows, results["before"], results["current"])
        for obs in results.values():
            pairs = list(zip(rows, obs, strict=True))
            direct = check.regional.measure([(r, o) for r, o in pairs if not r["review"]])
            self.assertEqual(2, direct["n"])
            self.assertIsNone(direct["precision"])
            self.assertIsNone(direct["recall"])
            guides = check.regional.measure([(r, o) for r, o in pairs if r["section"] == "visitor-guide"])
            self.assertEqual((6, 0, 3), (guides["correct"], guides["extra"], guides["missed"]))
            self.assertEqual(1, check.measure(rows, obs)["extra"])
        scores = check.measure(rows, results["current"])
        self.assertEqual([2, 0, 2], scores["conditional"])
        self.assertEqual([1, 1, 3], scores["locations"])
