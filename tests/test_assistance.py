from unittest import TestCase

import assistance_review as reader
from notice_demo import inspect
from tools.assistance_audit import exchange
from tools import operator_gate,read_outage


class AssistanceTests(TestCase):
    def test_staff_details_stay_attached_to_the_stairlift(self):
        text="🚈 工事期間中は階段昇降機をご利用ください。駅係員にお声掛けください。重量制限があります。"
        draft="工事期間中は階段昇降機をご利用ください。"
        out=inspect(text,draft)
        self.assertEqual(out["support"],["limit","staff","stairlift"])
        self.assertEqual(out["missing_support"],["limit","staff"])
        self.assertEqual(out["suggested"],[])
        self.assertEqual([text[a:b] for a,b in out["conditions"]][1],"駅係員にお声掛けください。")
        self.assertFalse(inspect(text,text)["missing_support"])
        self.assertFalse(inspect("1番線 エレベーターについて駅係員にお尋ねください。")["support"])

    def test_missing_stairlift_is_not_an_id(self):
        s="駅員の操作による階段昇降機。幅800mmまで。"
        self.assertEqual(inspect(s,"駅に到着。")["missing_support"],["dimensions","staff","stairlift"])
        self.assertFalse(inspect(s)["suggested"])
        self.assertEqual(read_outage.read(s,"copy")["support"]["dimensions"],[[s.index("幅"),len(s)]])

    def test_numeric_changes_keep_support_topics_and_original_evidence(self):
        source="操作は警備員にお申し出ください。階段昇降機を使います。積載量１４５㎏以下。幅65cmまで。準備に約８分かかります。"
        draft=source.replace("１４５㎏","156 kg").replace("65cm","６５ｃｍ").replace("８分","12分")
        out=inspect(source,draft)
        self.assertFalse(out["missing_support"])
        self.assertEqual(out["changed_support"],["capacity","duration"])
        self.assertEqual(out["support"],["capacity","dimensions","duration","staff","stairlift"])
        self.assertFalse(out["suggested"])
        self.assertIn("積載量１４５㎏以下。",[source[a:b] for a,b in out["conditions"]])
        self.assertEqual(inspect(source,source.replace("積載量１４５㎏以下。",""))["missing_support"],["capacity"])

    def test_distinguish_clock_readings_and_alternate_transport_time(self):
        self.assertEqual(inspect("階段昇降機。バスで約１５分かかります。閉鎖は８時５０分。")["support"],["stairlift"])
        self.assertFalse(inspect("警備員にお尋ねください。荷重70kgまで。準備には約6分。")["support"])
        self.assertFalse(inspect("階段昇降機は利用できません。")["suggested"])

    def test_measurement_change_remains_a_manual_question(self):
        notice="階段昇降機を設置。重量100kg以下。"
        self.assertEqual(inspect(notice,notice.replace("以下","以上"))["changed_support"],["capacity"])
        self.assertEqual(inspect(notice,notice.replace("100kg","１００ ㎏"))["changed_support"],[])

    def test_multiple_pairs_both_orders_leading_zeros_and_original_spans(self):
        for left,right in (("071","W2"),("8","V602"),("31","AB089")):
            t=f"🚇 Take elevator ({left} or {right}) to the hall.\nTake lift (3 or X91) to the street."
            seen=reader.predict(t,reader.load())
            self.assertCountEqual(seen["model"],[left,right,"3","X91"])
            for key,span in seen["evidence"].items():
                self.assertEqual(t[slice(*span)],key)
            for item in reader.contextualize(t):
                for key,a,b in item.codes:
                    self.assertEqual(t[a:b],key)
            alt=t.replace(f"({left} or {right})",f"({right} or {left})")
            self.assertEqual(inspect(t,alt)["prose"]["status"],"same")

    def test_never_normalize_ranges_conditions_inventory_or_goods(self):
        for text in ("Avoid lift (3 or A7).","Do not use lift (3 or A7).",
                     "Use lift (3 or A7) after repairs.","Elevator (3 or AB8) is unavailable.",
                     "Use lift (3 or A7) for deliveries only.","Take lift (3 or A7) floors up.",
                     "Take lift (3 or A7-9).","Use lift (3 and A7).",
                     "Use lift (3 or A7) to move goods.","Use lift (3 or A7) if possible."):
            self.assertEqual(reader.prepared(text),(text,{}),text)

    def test_mixed_id_self_conflict_points_to_recommendation(self):
        text="Lift 07 unavailable. Take lift (07 or B92)."
        out=reader.predict(text,reader.load())
        alert=out["conflicts"][0]
        self.assertEqual(alert["recommendation_span"][0],text.rindex("07"))
        self.assertEqual(alert["affected_spans"][0][0],text.index("07"))
        self.assertEqual(inspect(text,text)["prose"]["status"],"hold")

    def test_movement_deferral_keeps_equipment_comparison(self):
        src="Take elevator 42 to the plaza. Take elevator 32 to the bridge. Then take the lift down to the train."
        out=inspect(src,src.replace("42","ZZ").replace("32","42").replace("ZZ","32"))
        self.assertEqual(out["movements"]["status"],"manual")
        self.assertEqual(out["prose"]["status"],"changed")
        self.assertTrue(out["prose"]["movement_review"])
        self.assertTrue(out["prose"]["hold"])

    def test_edits_do_not_swap_step_or_exit_numbers(self):
        t="1. Take elevator 2 to exit 1.\n2. Take elevator 1 to platform 2."
        self.assertEqual(exchange(t,["1","2"]),"1. Take elevator 1 to exit 1.\n2. Take elevator 2 to platform 2.")
        with self.assertRaises(ValueError):
            exchange("1. Take elevator 2 to exit 1.",["1","2"])

    def test_operator_aliases(self):
        self.assertEqual(operator_gate.key("相模鉄道"),operator_gate.key("Sotetsu"))
        self.assertEqual(operator_gate.key("神戸市交通局"),operator_gate.key("Kobe City Subway"))
