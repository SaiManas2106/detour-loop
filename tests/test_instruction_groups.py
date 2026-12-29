import unittest

from tools.group_check import reader, check, audit


class InstructionGroupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def read(self, text):
        return reader.predict(text, self.weights)

    def test_delivery_does_not_change_next_passenger_instruction(self):
        for number in ("03", "82", "６"):
            data = self.read(f"展示品を搬入する場合は南側エレベーター（{number}号機）をご利用ください。"
                             "お客様はエレベーター（１９号機）をご利用ください。")
            self.assertEqual(["19"], data["model"])
            self.assertEqual(["6" if number == "６" else number], [x["id"] for x in data["goods"]])
            self.assertFalse(data["affected"])

    def test_staff_is_distinct_from_passenger_escort(self):
        for text, keys in (("駅員用エレベーター（９号機）をご利用ください。", ["9"]),
                           ("請改搭11、12號電梯，僅限員工使用。", ["11", "12"]),
                           ("직원 전용 4, 6호기 엘리베이터 이용 필요", ["4", "6"])):
            data = self.read(text)
            self.assertFalse(data["model"])
            self.assertEqual(keys, [e["id"] for e in data["staff"]])
            verdict = reader.compare(data, keys)
            self.assertTrue(verdict["hold"])
            self.assertEqual(keys, verdict["staff"])
        assist = self.read("Passengers may use the freight lift 8 with a staff escort.")
        self.assertEqual(["8"], assist["model"])
        self.assertTrue(assist["condition_spans"])

    def test_multiple_units_have_individual_original_offsets(self):
        for text, ids in (("🚇 請搭乘(A02號、B3號)電梯。", ["A02", "B3"]),
                          ("2층에서 3, 5, 09호기 승강기 이용 필요", ["09", "3", "5"]),
                          ("승강기(6호기)를 이용하시면 됩니다.", ["6"])):
            data = self.read(text)
            self.assertEqual(ids, data["model"])
            for code in ids:
                self.assertEqual(code, text[slice(*data["evidence"][code])])

    def test_no_invented_endpoints_or_hypothetical_instructions(self):
        for text in ("請勿使用(A11號、A12號)電梯。", "如果需要，請改搭(A11號、A12號)電梯。",
                     "請搭乘01～07號電梯。", "바닥에서 2~7호기 엘리베이터 이용 필요",
                     "만약 1호기가 고장 나면, 6, 8호기 엘리베이터 이용 필요"):
            self.assertFalse(self.read(text)["model"], text)

    def test_building_and_approach(self):
        text = "Use the lift in the South Terminal Building when arriving by rail."
        data = self.read(text)
        site, = data["access_points"]
        self.assertTrue(site["restriction"])
        self.assertEqual("South Terminal Building", text[slice(*site["place"])])
        self.assertFalse(self.read("Do not use the lift in the South Terminal.").get("access_points"))
        self.assertTrue(self.read("由北门到达的观众，请乘坐 05 号电梯至二层。")["condition_spans"])

    def test_two_statuses_do_not_make_a_detour(self):
        data = self.read("Bahnhof Mitte Aufzug 007 In Betrieb\nBahnhof Mitte Aufzug 001 Außer Betrieb")
        self.assertEqual(["001"], [x["id"] for x in data["affected"]])
        self.assertFalse(data["model"])
        for text in ("Wenn Aufzug 01 außer Betrieb", "Aufzug 01 ist nicht außer Betrieb",
                     "Ist Aufzug 01 außer Betrieb?", "Aufzug 01 war außer Betrieb."):
            self.assertFalse(self.read(text)["affected"], text)

    def test_frozen_previous_predictions(self):
        results = audit.read("assistance-groups-retest")
        self.assertEqual(audit.read("assistance-contexts-results")["current"], results["before"])
        scores = check.measure(check.fresh(followup=True), results["current"])
        self.assertEqual([13, 0, 0, 1], [scores[k] for k in ("correct", "extra", "missed", "warnings")])
        self.assertEqual([3, 0, 0], scores["conditional"])
        self.assertEqual([3, 0, 0], scores["goods"])

    def test_final_sources_keep_incomplete_lists_and_missed_conditions(self):
        rows = check.fresh(groups=True)
        self.assertEqual([[], [], []], [r["expected"] for r in rows if r["section"] == "new"])
        current = audit.read("assistance-groups-results")["current"]
        previous = audit.read("assistance-groups-baseline")
        check.compare(rows, {"before": previous, "current": current})
        for observations, outcomes, lists in [(previous, [5, 0, 7], 2), (current, [8, 0, 4], 4)]:
            metrics = check.measure(rows, observations)
            self.assertEqual(outcomes, [metrics[k] for k in ("correct", "extra", "missed")])
            self.assertEqual(lists, sum(bool(r["expected"]) and set(r["expected"]) == set(o["recommendations"])
                                        for r, o in zip(rows, observations, strict=True)))
        self.assertEqual([0, 0, 6], metrics["conditional"])
        self.assertEqual([0, 0, 3], metrics["locations"])
        self.assertEqual([0, 0, 7], metrics["goods"])
        self.assertEqual(1, metrics["unflagged"])
