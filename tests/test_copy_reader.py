import unittest
import unicodedata

import copy_reader as reader
from tools import train_units


class UnitRoles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def check(self, text, ids):
        p=reader.predict(text,self.weights)
        self.assertEqual(p["model"],sorted(ids),text)
        for key in p["model"]:
            a,b=p["evidence"][key]
            self.assertEqual(unicodedata.normalize("NFKC",text[a:b]),key)
        return p

    def test_training_is_reproducible_without_customer_data(self):
        self.assertEqual(train_units.rebuild()["weights"],reader.unit_weights())

    def test_group_order_not_numbers(self):
        for a,b in (("012","42"),("9","7"),("18","003")):
            for x,y in ((a,b),(b,a)):
                for sep in ("・","、","，"):
                    self.check(f"地下3階へはエレベーター{x}{sep}{y}号機をお使いください。",[a,b])
                self.check(f"승강기 {x}호기 중단. {y}호기를 이용해 주세요.",[y])
                self.check(f"엘리베이터 {x}호기 수리 중. {y}호기 이용 요망.",[y])

    def test_machine_and_status_controls(self):
        for t in ("에스컬레이터 88호기를 이용해 주세요.", "승강기 76호기 사용 불가.",
                  "엘리베이터를 수리합니다. 세탁기 72호기 사용 요망.",
                  "エレベーター23、28号機を使用しないでください。",
                  "エレベーター23・28号機をご利用ください（休止中）",
                  "승강기 02호기를 이용하지 마세요.", "엘리베이터 점검. 발전기 18호기를 사용하세요."):
            self.check(t,[])

    def test_list_comparison_preserves_zeros_and_requires_a_reference(self):
        self.assertEqual("manual",reader.compare_ids([],[])["status"])
        self.assertEqual("same",reader.compare_ids(["08","2"], ["2","08","2"])["status"])
        changed=reader.compare_ids(["08","2"], ["8","2"])
        self.assertEqual(["08"],changed["missing"])
        self.assertEqual(["8"],changed["extra"])
        self.assertEqual(["2"],reader.compare_ids(["2"],[])["missing"])

    def test_draft_is_a_list_not_prose_or_an_expanded_range(self):
        self.assertEqual(["04","A8"],reader.parse_ids("０４, a8"))
        self.assertEqual([],reader.parse_ids(" "))
        for value in ("A5,,A7","3–6","Take lift 4.","6,","4/5","A","<svg>",True):
            with self.assertRaises(ValueError):
                reader.parse_ids(value)
