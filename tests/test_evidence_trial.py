from collections import Counter
import copy
import unittest

from tools import evidence_trial as trial


class EvidenceTrialTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = trial.plan()

    def perfect(self, form):
        answers = []
        for i, (task, correct) in enumerate(self.tasks):
            assisted = trial.arm(form, i) == "pair"
            expand = assisted and (not correct or bool(set(correct) - set(task["pair"])))
            answers.append(dict(step=i, picked=correct.copy(), choice="lines" if correct else "absent",
                                opened=expand, ms=1000))
        return dict(form=form, release=trial.RELEASE, answers=answers)

    def test_six_stations_and_balanced_views_without_answers(self):
        payload = trial.payload(self.tasks)
        self.assertEqual(len(payload["tasks"]), 6)
        for t in payload["tasks"]:
            self.assertEqual(set(t), {"station", "question", "lines", "pair"})
            self.assertEqual(len(t["lines"]), 12)
        for form in "AB":
            pairs = Counter((trial.arm(form, i), kind) for i, kind in enumerate(trial.KINDS))
            self.assertEqual([1] * 6, list(pairs.values()))
        for i in range(6):
            self.assertNotEqual(trial.arm("A", i), trial.arm("B", i))

    def test_perfect_triage_is_an_oracle_only(self):
        result = trial.report([self.perfect("A"), self.perfect("B")], self.tasks)
        self.assertTrue(result["balanced"])
        for arm, opened in (("full", 72), ("pair", 52)):
            totals = result["totals"][arm]
            self.assertEqual((totals["verified_exact"], totals["lines"], totals["ms_per_exact"]),
                             (6, opened, 1000))

    def test_rejects_spurious_data_and_duplicated_sessions(self):
        base = self.perfect("A")
        for change in (dict(step=True), dict(step=1), dict(ms=-1), dict(ms=1.5), dict(ms=False),
                       dict(ms=86400001), dict(opened=1), dict(picked=[None]), dict(picked=[]),
                       dict(picked=[5, 5]), dict(picked=[13]), dict(picked=[True]), dict(choice="absent"),
                       dict(person="unknown"), dict(opened=False)):
            r = copy.deepcopy(base)
            r["answers"][0].update(change)
            with self.assertRaises(ValueError):
                trial.report([base, r], self.tasks)
        for r in (base, dict(base, form="C"), dict(base, release="old"), dict(base, answers=[])):
            with self.assertRaises(ValueError):
                trial.report([base, r], self.tasks)

    def test_uncertainty_partial_unverified_and_unsupported_are_distinct(self):
        demo = self.perfect("A")
        a = demo["answers"]
        a[0].update(picked=self.tasks[0][0]["pair"], opened=False)
        a[1].update(choice="absent", picked=[])
        a[2].update(opened=False)
        a[3].update(picked=list(range(12)))
        a[4].update(choice="unsure", picked=[])
        a[5].update(choice="lines", picked=[1])
        out = trial.report([demo], self.tasks)
        self.assertFalse(out["balanced"])
        p, f = out["totals"]["pair"], out["totals"]["full"]
        self.assertEqual([p["incomplete"], p["unsure"], p["unverified_absence"]], [1, 1, 1])
        self.assertEqual(p["verified_exact"], 0)
        self.assertEqual(p["ms_per_exact"], 3000)
        self.assertEqual([f["unnecessary_deferral"], f["overselected"], f["unsupported"]], [1, 1, 1])
        self.assertIsNone(f["ms_per_exact"])

    def test_include_the_cost_of_every_expansion(self):
        work = trial.workload()
        for split, totals in (("test", [260, 273, 258]), ("follow", [290, 297, 285])):
            for mode, target in zip(("hybrid", "third", "combined"), totals, strict=True):
                value = work[split][mode]
                self.assertEqual(target, value["total"])
                self.assertEqual(target, value["initial"] + value["absent_extra"] + value["incomplete_extra"])
