import unittest

import clause_model as cm
from tools import clause_check as bench, train_clauses as train
from tools.clause_examples import samples
from tools import clause_novelty as novelty


class ClauseTransfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = bench.reader.load()

    def read(self, text):
        return bench.reader.predict(text, self.weights)

    def test_features_ignore_digits_and_proper_names(self):
        a = cm.features("At Maple Square take lift 08 instead.")
        b = cm.features("At Cedar North take lift X-171 instead.")
        self.assertEqual(a, b)
        self.assertEqual("ride", cm.classify(a))
        self.assertEqual("other", cm.classify(cm.features("Please do not take lift 08.")))
        self.assertEqual("other", cm.classify(cm.features("Use lift 30."), {}))

    def test_folds_do_not_train_on_the_group_being_measured(self):
        rows = list(samples())
        self.assertEqual(292, len(rows))
        for dim in (0, 1):
            tested = []
            for group, fit, held in train.folds(rows, dim):
                self.assertTrue(all(r[dim] == group for r in held))
                self.assertFalse(any(r[dim] == group for r in fit))
                self.assertEqual(set(cm.CLASSES), {r[-1] for r in fit})
                tested.extend(held)
            self.assertCountEqual(tested, rows)

    def test_common_partition_compares_identical_families(self):
        a = bench.audit.read("clause-weights")["family_errors"]
        b = bench.audit.read("clause-transfer")["original_families"]
        self.assertEqual({k: n for k, (_, n) in a.items()}, {k: n for k, (_, n) in b.items()})
        self.assertEqual([74, 14], [sum(row[0] for row in fold.values()) for fold in (a, b)])

    def test_datetime_does_not_become_a_lift_or_hide_a_status(self):
        text = "Departures | Alternate elevator\n06:30 | A8\n07:30 | N9"
        self.assertEqual(["A8", "N9"], self.read(text)["model"])
        item = self.read("엘리베이터 6호기 운행 중단 (3/7, 08:00~12:00)")
        self.assertIn("6", {x["id"] for x in item["affected"]})
        self.assertFalse(self.read("エレベーター2基のうち1基が故障。")["affected"])

    def test_shutdown_interval_is_not_a_closed_alternative(self):
        row = self.read("운행정지 기간 중 승강기 17호기를 이용하여 주시기 바랍니다.")
        self.assertEqual(["17"], row["model"])
        self.assertNotIn("17", [v["id"] for v in row["affected"]])
        self.assertTrue(row["condition_spans"])

    def test_column_context_stops_at_breaks_wrong_width_and_non_units(self):
        prefix = "Date | Alternative lift\n"
        for cell in ("2 to 5", "Lift 08 is closed", "Level 4", "Lift 8 for staff only",
                     "Lift 3 for goods", "8 or 9?", "Lift 6 unavailable"):
            with self.subTest(cell=cell):
                self.assertFalse(self.read(prefix + "01 | " + cell)["model"])
        for stop in ("\n\n", "\n4 | 5 | 6\n", "\nVillage entrance\n"):
            row = self.read(prefix + "01 | 08" + stop + "02 | 09")
            self.assertEqual(["08"], row["model"])

    def test_time_and_worker_constraint_reaches_editor(self):
        text = "Date | Freight lift | Alternative lift\n06:00 | 18 | K07"
        source = self.read(text)
        for draft, expected in (("Use lift 18.", "goods"), ("Use lift K07.", "qualifier")):
            out = bench.reader.compare_draft(text, draft, source, self.read(draft))
            self.assertTrue(out["hold"])
            if expected == "goods":
                self.assertEqual(["18"], out["goods"])
            else:
                self.assertEqual(["K07"], out["qualifier"]["omitted"])

    def test_date_bound_tables_keep_printed_ids_and_flag_conflicting_roles(self):
        text = "기간 | 대체 승강기\n🚇 11:10 | 엘리베이터 Ｐ７, Ｐ８"
        row = self.read(text)
        self.assertEqual(["P7", "P8"], row["model"])
        self.assertEqual("Ｐ８", text[slice(*row["evidence"]["P8"])])
        self.assertTrue(self.read("Closed lift | Substitute lift\n2 | 2")["conflicts"])

    def test_rotated_columns_and_same_digits(self):
        rows, results = bench.check.synthetic(bench.column_cases.cases, bench.VERSIONS)
        self.assertEqual(192, len(rows))
        bench.check.compare(rows, results)
        for key in ("current", "cues"):
            m = bench.check.measure(rows, results[key])
            self.assertEqual([192, 0, 0, 192], [m[x] for x in ("correct", "extra", "missed", "warnings")])
            self.assertEqual([192, 0, 0], m["conditional"])
            self.assertEqual([192, 0, 0], m["goods"])

    def test_unseen_registry_never_accepts_cosmetic_renumbering(self):
        self.assertEqual(bench.template("Use lift 04 at Exit 18."),
                         bench.template("USE LIFT ９１ at exit 2!"))
        self.assertNotEqual(bench.template("Use lift 4."), bench.template("Do not use lift 4."))

    def test_preserve_first_measurement_and_remaining_misses(self):
        previous = bench.audit.read("assistance-roles-results")
        results = bench.audit.read("assistance-clauses-retest")
        self.assertEqual(previous["current"], results["before"])
        labels = bench.check.fresh(roles=True)
        bench.check.compare(labels, results)
        m = bench.check.measure(labels, results["current"])
        self.assertEqual([19, 0, 0, 4, 2], [m[k] for k in ("correct", "extra", "missed", "warnings", "unflagged")])
        self.assertEqual([6, 0, 1], m["conditional"])
        self.assertEqual([1, 0, 1], m["locations"])

    def test_registered_comparison_keeps_mixed_results_separate(self):
        rows = bench.check.fresh(clauses=True)
        scores = bench.audit.read("assistance-clauses-results")
        bench.check.compare(rows, scores)
        self.assertEqual(["course", "liverpool"], [r["id"] for r in rows if not bench.unseen(r)])
        fresh = [r for r in rows if bench.unseen(r)]
        self.assertEqual(17, len(fresh))
        self.assertEqual(17, len({r["pattern"] for r in fresh}))
        self.assertEqual(["watt", "vittoria"], [r["id"] for r in fresh if r["section"] == "new"])
        self.assertFalse(any(r["expected"] for r in fresh if r["section"] == "new"))
        self.assertEqual(scores["cues"], scores["current"])
        for name, result in scores.items():
            kept = [v for r, v in zip(rows, result, strict=True) if bench.unseen(r)]
            metrics = bench.check.measure(fresh, kept)
            want = [6, 4, 15] if name == "before" else [7, 4, 14]
            self.assertEqual(want, [metrics[k] for k in ("correct", "extra", "missed")])
            self.assertEqual([0, 0, 7], metrics["conditional"])
            self.assertEqual([1, 0, 4], metrics["goods"])
            self.assertEqual([0, 1], [metrics["warnings"], metrics["unflagged"]])

    def test_strict_folds_drop_equivalent_inputs_in_all_languages(self):
        rows = list(samples())
        for by_family in (True, False):
            held = []
            for _, train_rows, test_rows in novelty.disjoint(rows, family=by_family):
                self.assertTrue(train_rows and test_rows)
                self.assertTrue({novelty.vector(r) for r in train_rows}.isdisjoint(
                    novelty.vector(r) for r in test_rows))
                self.assertEqual(set(cm.CLASSES), {r[-1] for r in train_rows})
                if by_family:
                    self.assertTrue({r[0] for r in train_rows}.isdisjoint(r[0] for r in test_rows))
                held.extend(test_rows)
            self.assertCountEqual(rows, held)

    def test_repeated_model_inputs_and_remaining_errors_are_visible(self):
        stats = bench.audit.read("clause-novelty")
        self.assertEqual([223, 277], [stats["family_overlap"], stats["language_overlap"]])
        self.assertEqual([18, 4], [stats[k]["errors"] for k in ("original", "original_with_expansion")])
        self.assertEqual(58, stats["expanded"]["distinct"])
        strict = stats["family_and_vector"]
        self.assertEqual(63, strict["errors"])
        self.assertEqual(14, strict["confusion"]["staff to ride"])

    def test_only_a_fault_on_the_same_subject_can_add_a_warning(self):
        for text in ("7、9号电梯更新，前方出口暂停使用。", "17、19號電梯並未暫停使用。",
                     "전용 엘리베이터 2호기 정비, 출구 이용 중단", "乗客用エレベーター1号機は点検中、別の設備は休止中。"):
            with self.subTest(text=text):
                self.assertFalse(self.read(text)["affected"])
        for text, expected in (("14,15,16号电梯暂停使用。", {"14", "15", "16"}),
                               ("关于停用地下2、4号电梯的通知", {"2", "4"})):
            self.assertEqual(expected, {r["id"] for r in self.read(text)["affected"]})

    def test_tail_range_is_not_a_complete_list(self):
        for text in ("请改搭7、9号电梯到12号。", "請改搭8、14號電梯至20號。"):
            self.assertFalse(self.read(text)["model"])
