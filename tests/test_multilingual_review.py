import unittest

import assistance_review as reader
import notice_demo
from access_evidence import key
from tools import read_outage


class MultilingualTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def inspect(self, value):
        out = reader.predict(value, self.weights)
        for label in out["model"]:
            self.assertEqual(label, key(value[slice(*out["evidence"][label])]))
        return out

    def test_explicit_commands_and_literal_lists(self):
        for phrase in ("Utilice los ascensores {} y {}.", "Prenez les ascenseurs {} et {}.",
                       "Nehmen Sie die Aufzüge {} und {}.", "Neem de liften {} en {}.",
                       "Pegue os elevadores {} e {}."):
            for a, b in (("012", "４５"), ("B-７", "94")):
                with self.subTest(phrase=phrase, a=a):
                    self.assertEqual(sorted([key(a), key(b)]), self.inspect("♿ " + phrase.format(a, b))["model"])

    def test_markers_and_postfix(self):
        for text in ("Empruntez l’ascenseur n° 52.", "Skorzystaj z windy nr 52.",
                     "Bitte den Aufzug Nr. 52 benutzen.", "Prendere l'ascensore 52.",
                     "Pegue o elevador nº 52.", "Neem de lift 52."):
            with self.subTest(text=text):
                self.assertEqual(["52"], self.inspect(text)["model"])

    def test_avoid_non_passenger_numbers(self):
        for text in ("Não utilize o elevador 14.", "Utilice el ascensor 2 al 5.",
                     "Utilice el ascensor 2026.", "Utilice el ascensor 3º piso.",
                     "Utilice el ascensor 3 personas.", "Benutzen Sie den Aufzug 18 nicht.",
                     "Utilice el ascensor 5 solo para personal.", "Ne prenez pas l'ascenseur 5.",
                     "Utilisez l’ascenseur 19 pour les marchandises.", "Pegue o elevador 02 para entregas.",
                     "화물 승강기 7호기와 8호기를 이용하세요.", "승강기 7호기와 8호기를 이용하지 마세요.",
                     "승강기 7호기 또는 에스컬레이터 8호기를 이용하세요."):
            with self.subTest(text=text):
                self.assertEqual([], self.inspect(text)["model"])

    def test_group_scope_and_shared_suffix(self):
        for text in ("엘리베이터 １２호기와 ２１호기(전층 운행)를 이용하세요.",
                     "승강기 １２·２１호기 또는 에스컬레이터를 타고 9층에서 하차"):
            self.assertEqual(["12", "21"], self.inspect(text)["model"])
        self.assertEqual(["36"], read_outage.read("Neem de lift 36.", "copy")["recommended_ids"])

    def test_separate_closure_and_passenger_steps(self):
        for text in ("El ascensor 19 está fuera de servicio. Utilice el ascensor 71.",
                     "Der Aufzug 19 ist defekt. Nehmen Sie den Aufzug 71.",
                     "승강기 19호기는 운행이 중단됩니다. 승강기 71호기를 이용하세요."):
            with self.subTest(text=text):
                out = self.inspect(text)
                self.assertEqual(["71"], out["model"])
                self.assertEqual({"19"}, {p["id"] for p in out["affected"]})
        for text in ("El ascensor 19 no está fuera de servicio.", "승강기 7호기가 운행을 중단하지 않습니다."):
            self.assertFalse(self.inspect(text)["affected"])

    def test_assistance_is_a_decision_even_without_numbers(self):
        for text in ("Mobilitätseingeschränkte Reisende können sich an den Service wenden.",
                     "For travelers with disabilities, contact the help desk.",
                     "If you would like assistance boarding, please wait at the meeting point."):
            out = self.inspect(text)
            self.assertTrue(out["condition_spans"])
            self.assertTrue(reader.compare(out, [])["hold"])
        for text in ("A wheel chair is available.", "Facilities for passengers with disabilities. Take the lift.",
                     "Rollstuhlgerechte Räume vorhanden.", "Please use the lift to the garage."):
            self.assertFalse(self.inspect(text)["condition_spans"])

    def test_deleted_access_condition_survives_matching_ids(self):
        draft = "Utilice el ascensor 03."
        source = "Para personas con discapacidad, utilice el ascensor 03."
        result = notice_demo.inspect(source, draft)["prose"]
        self.assertEqual(["03"], result["qualifier"]["omitted"])
        self.assertNotEqual("same", result["status"])
