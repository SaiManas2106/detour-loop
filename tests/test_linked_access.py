import unittest

import assistance_review as reader


class LinkedAccessTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def read(self, text):
        return reader.predict(text, self.weights)

    def test_numeric_suffix_before_and_after(self):
        for text, ids in (
                ("３１호기 승강기를 타고 5층에서 내리세요.", ["31"]),
                ("엘레베이터 41, 52호기를 이용", ["41", "52"]),
                ("엘리베이터 ３호기 탑승", ["3"])):
            self.assertEqual(self.read(text)["model"], ids)
        for text in ("화물 １２호기 승강기를 타고 5층에서 내리세요.",
                     "14호기 엘리베이터 앞", "9호기 승강기를 타지 마세요.",
                     "승강기 19호기 이용 시간", "엘리베이터 8호기 탑승 가능 시간",
                     "6.8호기 엘리베이터 탑승", "승강기 21호기 탑승 시 주의사항",
                     "점검 중인 18호기 엘리베이터", "22호기 엘리베이터를 이용하지 마세요."):
            self.assertEqual(self.read(text)["model"], [])

    def test_audience_may_precede_the_instruction(self):
        for text in (
                "The stairs are unsuitable for passengers with disabilities. These passengers should contact staff.",
                "Mobilitätseingeschränkte Personen erreichen den Zug nicht.\nBetroffene Reisende wenden sich an uns.",
                "Replacement buses may lack wheelchair access. In this case advance booking is required.",
                "El ascensor no llega al mirador. Para subir en ascensor hay que usar las escaleras al final.",
                "Si necesita asistencia, llame al servicio de atención."):
            with self.subTest(text=text):
                row = self.read(text)
                self.assertTrue(row["condition_spans"])
                self.assertTrue(reader.compare(row, [])["hold"])

    def test_do_not_carry_help_across_paragraphs_questions_or_other_topics(self):
        for text in ("There is wheelchair access.\n\nAffected customers should call us.",
                     "Do you need special assistance? Please call us.",
                     "There is a wheelchair entrance. The store closes at five. Please call us.",
                     "Wheelchairs available. Please contact the florist.",
                     "No need to call for assistance.", "Advance booking is required for dinners."):
            with self.subTest(text=text):
                self.assertFalse(self.read(text)["condition_spans"])

    def test_ids_are_bound_to_their_own_branch(self):
        src = "Option A\nPrenez l’ascenseur 19.\nOption B\nPrenez l’ascenseur 07."
        self.assertEqual([["19"], ["07"]], [i["ids"] for i in self.read(src)["qualified"]])
