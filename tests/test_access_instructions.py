import unittest

import assistance_review as reader
import notice_demo
from tools import read_outage


class AccessInstructionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def inspect(self, value):
        return reader.predict(value, self.weights)

    def test_action_and_restricted_access_do_not_require_a_lift_number(self):
        for text in (
            "For step-free access, take the bus at platform 11.",
            "If you require assistance, call 2222.",
            "Wheelchair users should contact station staff.",
            "If you cannot climb the stairs, use the south entrance.",
            "Les voyageurs à mobilité réduite doivent prendre le bus.",
            "Pasajeros con movilidad reducida deben utilizar la entrada lateral.",
            "Für Reisende mit eingeschränkter Mobilität bitte den Aufzug benutzen.",
            "車いすの方は北側のエレベーターをご利用ください。",
        ):
            with self.subTest(text=text):
                out = self.inspect(text)
                self.assertFalse(out["model"])
                self.assertTrue(out["condition_spans"])
                self.assertTrue(reader.compare(out, [])["hold"])
                self.assertFalse(out["affected"])

    def test_do_not_turn_an_amenity_or_unrelated_sentence_into_an_instruction(self):
        for text in ("Step-free access is available via the lift.",
                     "Use our wheelchair-accessible bus services.",
                     "Wheelchairs available. Take the lift to the exit.",
                     "The building has facilities for people with reduced mobility.",
                     "Lift access to the deck is available at the station.",
                     "Need assistance? Contact the station team.",
                     "Elevator maintenance is complete. Use the main gate.",
                     "Take lift 31 to the garage.", "Driving directions\nTake lift 17."):
            with self.subTest(text=text):
                old = reader.predict_restrictions(text, self.weights)
                self.assertEqual(old["condition_spans"], self.inspect(text)["condition_spans"])

    def test_modes_hold_independently_and_do_not_cross_blank_lines(self):
        text = "🚈\r\nBy bus:\r\nCross the street.\r\nTake lift 23.\r\nDriving directions\r\nPark at level B.\r\nUse lift 09."
        row = self.inspect(text)
        self.assertEqual([["23"], ["09"]], [i["ids"] for i in row["qualified"]])
        self.assertEqual("By bus:\r\nCross the street.\r\nTake lift 23", text[slice(*row["qualified"][0]["span"])])
        for gap in ("\n", "Header:\n", "Staff | deliveries\n"):
            changed = text.replace("Cross the street.", gap)
            self.assertNotIn("23", [k for x in self.inspect(changed).get("qualified", []) for k in x["ids"]])

    def test_dropped_access_condition_reaches_desk_and_cli(self):
        s = "When travelling by tram, take lift 08."
        self.assertEqual(["08"], notice_demo.inspect(s, "Take lift 08.")["prose"]["qualifier"]["omitted"])
        plain = "For step-free access, take the shuttle from platform 3."
        self.assertTrue(read_outage.read(plain, "copy")["condition_spans"])
        out = notice_demo.inspect(plain, "Take the shuttle from platform 3.")["prose"]
        self.assertTrue(out["qualifier"]["different"] and out["hold"])

    def test_preserve_literal_ride_after_exit_numbers_and_floor_ranges(self):
        for s, label, key in (
            ("🚇 7번 출구. 승강기(１２호기)에서 내린 후 우회전하세요.", "１２", "12"),
            ("엘리베이터 (02호기)에서 하차 후 5번 출구로 이동", "02", "02"),
            ("１～９号機があります。右側が８号機病院専用エレベーターです。こちらで5階までお上がりください。", "８", "8"),
        ):
            with self.subTest(s=s):
                result = self.inspect(s)
                self.assertEqual([key], result["model"])
                self.assertEqual(label, s[slice(*result["evidence"][key])])
                self.assertEqual([key], read_outage.read(s, "copy")["recommended_ids"])

    def test_dont_guess_from_ranges_inventory_or_private_steps(self):
        for text in ("2～6号機病院専用エレベーターです。こちらで2階までお上がりください。",
                     "5号機は職員専用エレベーターです。こちらで1階までお上がりください。",
                     "7号機は病院専用エレベーターです。",
                     "5号機はホテル専用エレベーターです。9号機はこちらで3階までお上がりください。",
                     "직원 전용 엘리베이터(32호기)에서 내린 후 우회전하세요.",
                     "엘리베이터(22호기)에서 내린 후 직진하세요. 점검 중.",
                     "승강기(4호기) 사용 금지", "3번 출구에서 내린 후 8층으로 이동"):
            with self.subTest(text=text):
                self.assertEqual(reader.predict_restrictions(text, self.weights)["model"], self.inspect(text)["model"])
