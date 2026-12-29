from collections import Counter
import copy
from pathlib import Path
import tempfile
import unittest

from tools import carryover as trial
from tools import entrance_check as entrances
from tools import passage_check as passages


class TransferEvidence(unittest.TestCase):
    def test_gate_and_complete_coverage_of_station_labels(self):
        labels = entrances.labels()
        self.assertEqual(["sd-dec"], [r["id"] for r in labels if not r["review"]])
        seen = trial.audit.read("assistance-entrances-results")["reading"]
        self.assertEqual(set(seen), set(entrances.VERSIONS))
        for results in seen.values():
            obs = entrances.locations(labels, results)
            self.assertEqual([True], obs["sd-dec"]["highlighted"])
            self.assertEqual([False, True], obs["yu-ts"]["highlighted"])
            self.assertFalse(any(v["extras"] or v["false_affected"] for v in obs.values()))

    def test_rotation_inputs_are_balanced_and_keep_every_id(self):
        cases = list(entrances.identity_cases.cases())
        self.assertEqual(len({r["text"] for r in cases}), 208)
        self.assertEqual(sorted(Counter(r["family"] for r in cases).values()), [26] * 8)
        effects = trial.audit.read("assistance-entrances-results")["challenge"]
        self.assertEqual(set(effects), {r["family"] for r in cases})
        self.assertFalse(any(v["lost"] for v in effects.values()))
        self.assertFalse(any(v["current"]["errors"] for v in effects.values()))
        self.assertEqual(26, effects["exit"]["before"]["counts"]["extra"])
        self.assertEqual(156, sum(len(r["expected"]) for r in cases))
        self.assertEqual(78, sum(len(r["affected"]) for r in cases))

    def test_follow_up_never_enters_operator_estimate(self):
        rows = passages.labels(confirm=True)
        self.assertEqual(len(rows), 5)
        for r in rows:
            self.assertIn("outside direct operator outages", r["review"])
        data = trial.audit.read("assistance-confirmation-results")
        for observed in data.values():
            score = passages.regional.measure(list(zip(rows, observed, strict=True)))
            self.assertEqual([score[k] for k in ("correct", "extra", "missed", "unflagged")],
                             [3, 0, 1, 2])
            self.assertEqual(passages.covered(rows, observed), ["os-1"])

    def test_capture_is_bound_to_both_identity_and_content(self):
        label = dict(id="one", sha256=trial.audit.digest("elevator"))
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "notes.json"
            for value in ('[{"id":"two","text":"elevator"}]', '[{"id":"one","text":"stairs"}]'):
                path.write_text(value, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Check source"):
                    list(passages.captured(path.parent, path.name, [label]))


class EarlierCopy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = trial.audit.read("real-boston")
        cls.selected = trial.pairs(cls.rows)

    def test_order_does_not_change_selection_or_mix_locations(self):
        self.assertEqual(trial.pairs(self.rows[::-1]), self.selected)
        self.assertEqual(len(self.selected), 18)
        self.assertEqual(len({trial.station(b) for _, b in self.selected}), 18)
        for a, b in self.selected:
            self.assertLess(a["created"], b["created"])
            self.assertLessEqual(a["modified"], b["created"])
            self.assertEqual(trial.station(a).lower(), trial.station(b).lower())
            self.assertEqual(a["expected"], [b["lift"]])
            self.assertEqual(b["expected"], [a["lift"]])

    def test_no_repetition_or_future_copy(self):
        a, b = self.selected[0]
        self.assertFalse(trial.pairs([a, dict(b, header="Other " + b["header"])]))
        self.assertFalse(trial.pairs([dict(a, modified=b["created"] + 1), b]))
        self.assertFalse(trial.pairs([dict(a, expected=a["expected"] + ["other"]), b]))
        with self.assertRaises(ValueError):
            trial.pairs([a, a, b])

    def test_forms_balance_aid_and_draft_without_repeat_exposure(self):
        observed = Counter()
        for tasks in trial.forms().values():
            self.assertEqual(sorted(t["index"] for t in tasks), list(range(12)))
            self.assertEqual(sorted(Counter((t["earlier"], t["assisted"])
                                           for t in tasks).values()), [3] * 4)
            observed.update((t["index"], t["earlier"], t["assisted"]) for t in tasks)
        self.assertEqual(len(observed), 48)
        self.assertEqual(set(observed.values()), {1})

    def test_referrals_do_not_count_as_correct(self):
        hold = dict(status="hold", blocked=["42"])
        manual = dict(status="manual", blocked=[])
        record = dict(lift="42", earlier=hold, matching=manual)
        for d in (hold, manual):
            d.update(number_absent=False, header_match=False)
        self.assertEqual(trial.totals([record])["reader"]["exact"], 1)
        self.assertEqual(trial.totals([record])["reader"]["referred_matching"], 1)
        hold["blocked"] = ["85"]
        self.assertEqual(trial.totals([record])["reader"]["caught"], 0)

    def test_show_all_comparators_and_preserve_predeclared_records(self):
        first = trial.audit.read("assistance-reuse")
        extra = trial.audit.read("assistance-reuse-extended")
        before = copy.deepcopy((first, extra))
        data = trial.payload(self.selected, first, extra)
        self.assertEqual(before, (first, extra))
        for mode, totals in data["totals"].items():
            self.assertEqual(totals["reader"]["caught"], 18)
            self.assertEqual(totals["reader"]["false"], 0)
            self.assertEqual(totals["reader"]["exact"], 36 if mode == "full" else 18)
            self.assertEqual(totals["header_match"]["false"], 0 if mode == "body" else 18)
            self.assertEqual(totals["body_match"]["false"], 18 if mode == "warning" else 0)
        extra["full"]["records"].reverse()
        with self.assertRaisesRegex(ValueError, "pairing"):
            trial.payload(self.selected, first, extra)
