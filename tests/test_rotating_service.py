import unittest

import assistance_review as reader


class RotationTest(unittest.TestCase):
    def compare(self, text):
        old, new = (f(text, reader.load()) for f in (reader.predict_phases, reader.predict))
        for key in ("model", "goods", "staff", "availability", "work_windows"):
            self.assertEqual(old.get(key), new.get(key))
        self.assertTrue(all(v in new["condition_spans"] for v in old["condition_spans"]))
        return new

    def test_explicit_units_and_overnight_exception_are_separate(self):
        text = ("🚇 エレベーターの点検。期間中は０７号機と⑪号機を交互に点検し、1台のみ運転します。"
                "１０月３日の夜間は２台同時に運転停止します。")
        result = self.compare(text)
        self.assertEqual({v["id"] for v in result["affected"]}, {"07", "11"})
        self.assertTrue({"０７", "⑪"} <= {text[slice(*v["span"])] for v in result["affected"]})
        self.assertFalse(result.get("work_windows"))
        self.assertFalse(result["model"])
        evidence = [text[slice(*s)] for s in result["condition_spans"]]
        self.assertTrue(any("交互" in t for t in evidence))
        self.assertTrue(any("夜間" in t for t in evidence))
        self.assertTrue(reader.compare(result, [])["hold"])

    def test_dated_rows_and_non_lift_boundary(self):
        text = ("エレベーターの更新工事は一基ずつ行います。\n"
                "７号機（北側）は９月１日から９月９日まで改修工事です。\n"
                "09号機（南側）は９月１１日から９月３０日まで改修工事です。\n"
                "発電機の更新工事\n５号機は１０月１日に点検。")
        result = self.compare(text)
        self.assertEqual({v["id"] for v in result["affected"]}, {"7", "09"})
        self.assertFalse(result["model"])
        self.assertFalse(result.get("work_windows"))

    def test_qualified_service_is_not_an_operating_car(self):
        for body in ("エレベーター点検中は１台だけ運転します。", "工事期間中は階段のみのご利用です。",
                     "エレベーター７号機と１９号機の更新工事中は１基だけ運転します。",
                     "エレベーターの案内。夜間は管理室にご連絡ください。",
                     "エレベーターの営業時間外の場合は窓口にご相談ください。",
                     "エレベーターは使用できません。\n階段または別館のエレベーターをご利用ください。",
                     "車いすでエレベーターを利用するお客様へ。\n改札のインターホンで係員にお申し付けください。"):
            with self.subTest(body=body):
                result = self.compare(body)
                self.assertTrue(result["condition_spans"])
                self.assertFalse(result["model"] or result["affected"])

    def test_no_new_claims_after_cancellation_or_change_of_topic(self):
        for text in ("エレベーター５号機と８号機を交互に点検する予定はありません。",
                     "エレベーターは２台あります。階段のみの写真です。",
                     "エレベーターの点検は中止です。５号機と８号機を交互に点検。",
                     "エレベーターを点検する場合は１号機と２号機を交互に停止します。",
                     "エレベーターの改修工事。\n\n１号機と２号機を順次点検。",
                     "エレベーターの点検。発電機３号機と４号機は交互に点検。",
                     "職員専用のエレベーター５号機と８号機は交互に点検。"):
            with self.subTest(text=text):
                old = reader.predict_phases(text, reader.load())
                result = self.compare(text)
                for key in ("affected", "condition_spans"):
                    self.assertEqual(result[key], old[key])
