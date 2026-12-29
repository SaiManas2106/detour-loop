import unittest

from tools.layout_check import VERSIONS, check, reader, notice_layout_cases, audit


class NoticeLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def read(self, text):
        return reader.predict(text, self.weights)

    def test_explicit_cells_only_and_exact_original_digits(self):
        text = "🚆 Level 4\n貨物用エレベーター\n積載量 4トン 2台\n０８号機・９号機（幅2m）1階～3階\n乗用エレベーター\n2号機"
        data = self.read(text)
        self.assertEqual(["08", "9"], [x["id"] for x in data["goods"]])
        self.assertEqual(["０８", "９"], [text[slice(*x["span"])] for x in data["goods"]])
        self.assertFalse(data["model"])
        self.assertFalse(data["affected"])

    def test_no_header_leak_or_general_freight_permission(self):
        for separator in ("\n\n", "\nPassenger elevators\n", "\nSee the reception desk.\n"):
            source = "Freight elevators\nLift 8 | Lift 13" + separator + "Lift 20"
            data = self.read(source)
            self.assertEqual(["8", "13"], sorted((x["id"] for x in data["goods"]), key=int))
            draft = "Use lift 13."
            result = reader.compare_draft(source, draft, data, self.read(draft))
            self.assertEqual(["13"], result["goods"])
            self.assertTrue(result["hold"])

    def test_parking_condition_stops_before_other_directions(self):
        src = "If you park by gate 9, look for the lifts. Take lift 08. Take lift 09."
        row = self.read(src)
        guarded = {k for g in row["qualified"] for k in g["ids"]}
        self.assertEqual({"08"}, guarded)
        draft = "Take lift 08. Take lift 09."
        decision = reader.compare_draft(src, draft, row, self.read(draft))
        self.assertEqual(["08"], decision["qualifier"]["omitted"])

    def test_change_in_lobby_matters_even_without_numbers(self):
        src = "Use the lift in the lobby by platform 4."
        dst = src.replace("4", "5")
        a, b = self.read(src), self.read(dst)
        self.assertFalse(a["model"])
        self.assertEqual("lobby by platform 4", a["access_points"][0]["key"])
        self.assertEqual("changed", reader.compare_draft(src, dst, a, b)["status"])

    def test_explicit_replacement_clauses_in_different_languages(self):
        for text in ("Ascensor 08 fuera de servicio. Utilice el ascensor nº 19.",
                     "Winda nr 08 jest nieczynna. Prosimy korzystać z windy nr 19.",
                     "Elevador 08 fora de serviço. Utilize o elevador 19.",
                     "L’ascenseur n° 08 est en panne. Veuillez utiliser l’ascenseur n° 19.",
                     "０８号機のエレベーターは停止中です。１９号機のエレベーターをご利用ください。",
                     "08호기 엘리베이터 운행 중단. 19호기 엘리베이터 이용 바랍니다."):
            with self.subTest(text=text):
                d = self.read(text)
                self.assertEqual(["19"], d["model"])
                self.assertEqual(["08"], [r["id"] for r in d["affected"]])
                self.assertTrue(reader.compare(d, ["08"])["hold"])

    def test_do_not_extend_an_instruction_into_an_unrelated_id(self):
        guarded = self.read("如果5號電梯暫停使用，請改搭09號電梯。")
        self.assertEqual(["09"], guarded["model"])
        self.assertTrue(guarded["condition_spans"])
        for text in ("No utilice el ascensor 18.", "Não utilize o elevador 18.",
                     "Nie korzystać z windy nr 18.", "¿Utilice el ascensor 18?",
                     "Use o elevador 12-18.", "若停電，建議搭乘06,12,18號電梯。"):
            self.assertFalse(self.read(text)["model"], text)

    def test_controlled_pairs(self):
        rows, results = check.synthetic(notice_layout_cases.cases, VERSIONS)
        check.compare(rows, results)
        self.assertEqual(148, len(rows))
        for name, expected in (("before", [52, 16, 24]), ("current", [76, 0, 0])):
            values = check.measure(rows, results[name])
            self.assertEqual(expected, [values[k] for k in ("correct", "extra", "missed")])
        self.assertEqual([40, 0, 0], values["conditional"])
        self.assertEqual([32, 0, 0], values["goods"])
        self.assertEqual([20, 0, 0], values["staff"])
        self.assertEqual([20, 0, 0], values["locations"])
        self.assertEqual(8, values["warnings"])

    def test_last_sample_is_now_development_only(self):
        previous = audit.read("assistance-groups-results")["current"]
        results = audit.read("assistance-layout-retest")
        self.assertEqual(previous, results["before"])
        scores = check.measure(check.fresh(groups=True), results["current"])
        self.assertEqual([12, 0, 0, 1], [scores[k] for k in ("correct", "extra", "missed", "warnings")])
        self.assertEqual([7, 0, 0], scores["goods"])
        self.assertEqual([6, 0, 0], scores["conditional"])
        self.assertEqual([3, 0, 0], scores["locations"])

    def test_first_layout_followup_keeps_the_misses_and_separates_domains(self):
        labels = check.fresh(layout=True)
        results = audit.read("assistance-layout-results")
        self.assertEqual(19, len(labels))
        self.assertFalse(any(r["expected"] for r in labels if r["section"] == "new"))
        included = [i for i, r in enumerate(labels) if r["section"] not in ("prior", "related")]
        self.assertEqual(16, len(included))
        self.assertEqual(3, sum(len(r["expected"]) for r in labels if r["section"] == "campus-outage"))
        check.compare(labels, results)
        for readings in results.values():
            m = check.measure([labels[i] for i in included], [readings[i] for i in included])
            self.assertEqual([6, 6, 4], [m[key] for key in ("correct", "extra", "missed")])
