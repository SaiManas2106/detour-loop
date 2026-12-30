import unittest

import assistance_review as reader
import closure_evidence
import lift_locations
from notice_demo import inspect
from tools import closure_edits


class ClosureEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def compare(self, text):
        before = reader.predict_wayfinding(text, self.weights)
        current = reader.predict(text, self.weights)
        for k in ("model", "warnings", "staff", "goods", "condition_spans", "maintenance", "evidence"):
            self.assertEqual(before.get(k), current.get(k), k)
        return current

    def test_explicit_scope_identity_and_source_coordinates(self):
        for text, raw, expected in (
            ("Aufzug 20, der zum Gleis 4 führt, ist ausgefallen.", "20", "20"),
            ("Heute bleibt der Fahrstuhl R8, der zu den Gleisen 5 und 6 führt, gesperrt.", "R8", "R8"),
            ("Aufzug Nr. 033 am Bahnsteig 7 bleibt derzeit außer Betrieb.", "033", "033"),
            ("L’ascensore ZX 081 della stazione di Porto è fuori servizio.", "ZX 081", "ZX081"),
            ("Sarà fermo l'impianto di risalita (ascensore NB329).", "NB329", "NB329"),
            ("Ascensore 24B al binario 8 risulta guasto.", "24B", "24B"),
            ("⚠ Ascensore n. 004 sarà temporaneamente indisponibile.", "004", "004"),
            ("Aufzug L-12 am Gleis 2 ist stillgelegt.", "L-12", "L12"),
        ):
            with self.subTest(text=text):
                data = self.compare(text)
                self.assertEqual([(expected, raw)], [(item["id"], text[slice(*item["span"])])
                                                    for item in data["affected"]])
                self.assertFalse(data["model"])
                self.assertEqual([expected], inspect(text, "Use lift "+expected+".")["prose"]["blocked"])
                self.assertFalse(inspect(text, "Use lift 96.")["prose"]["blocked"])

    def test_reopening_negation_conditional_location_and_quantity(self):
        for text in (
            "Aufzug 05 am Gleis 3 ist wieder in Betrieb.", "Der Fahrstuhl 13 ist nicht defekt.",
            "Falls Aufzug 27 ausfällt, nehmen Sie Aufzug 12.", "Ist Aufzug 77 defekt?",
            "Aufzug 58 am Gleis 2 bleibt offen, die Treppe ist gesperrt.",
            "Aufzug 4 am Gleis 7 ist betriebsbereit und der Zugang ist gesperrt.",
            "Aufzug 3 zum Gleis 4. Die Tür ist defekt.", "Aufzug 2 bis 4 ist gesperrt.",
            "Aufzug 07/08 ist außer Betrieb.", "Aufzug 3 und 4 sind außer Betrieb.",
            "Aufzug am Gleis 3 ist defekt.", "Aufzug 600 kg ist ausgefallen.",
            "Aufzug 12:45 ist gesperrt.", "Aufzug 22.09.2025 außer Betrieb.",
            "L'ascensore 51 non sarà fermo.", "In caso di ascensore 25 fuori servizio, chiamare.",
            "Se l’ascensore 23 è fuori servizio utilizzare la scala.",
            "L'ascensore 30 sarà nuovamente in servizio.", "Fermo il treno al binario 6 (ascensore 02).",
            "Ascensore 07 della stazione di Centro è disponibile ma il treno è sospeso.",
            "Ascensore 11 in funzione. Scala mobile fuori servizio.",
            "Ascensore di banchina 2 fuori servizio.", "Fermo l'impianto (ascensore 4/5).",
            "Fermo l’impianto (ascensore NR12).",
        ):
            with self.subTest(text=text):
                self.assertEqual([], list(closure_evidence.identifiers(text)))

    def test_one_asset_cannot_receive_another_id_from_a_suffix(self):
        for start, unit, suffix in (("Aufzug", "NE08", "E08"), ("Ascensore", "N011", "011")):
            text = start+" "+unit+(" ist defekt." if start == "Aufzug" else " è guasto.")
            data = self.compare(text)
            self.assertEqual([unit], [r["id"] for r in data["affected"]])
            self.assertEqual([], inspect(text, "Use lift "+suffix+".")["prose"]["blocked"])
            self.assertEqual([unit], inspect(text, "Use lift "+unit+".")["prose"]["blocked"])

    def test_a_real_conflict_stays_visible(self):
        text = "Ascensore CB07 risulta guasto. Use lift CB07."
        data = self.compare(text)
        self.assertIn("CB07", data["model"])
        self.assertEqual(["CB07"], [r["id"] for r in data["conflicts"]])
        self.assertIn("CB07", inspect(text, "Use lift CB07.")["prose"]["disputed"])
        self.assertIn("affected", [r["role"] for r in inspect(text)["marks"]])

    def test_no_propagation_to_second_lift(self):
        text = "È fermo l'ascensore MX19. Utilizzare l'ascensore 32."
        data = self.compare(text)
        self.assertEqual(["32"], data["model"])
        self.assertEqual(["MX19"], [r["id"] for r in data["affected"]])
        self.assertEqual([], inspect(text, "Use lift 32.")["prose"]["blocked"])

    def test_comparison_counts_only_evidence_of_reusing_the_wrong_unit(self):
        packet = closure_edits.demo()
        self.assertEqual(24, len(packet["rows"]))
        self.assertEqual({"caught": 24, "extra": 0, "drafts": 48}, packet["summary"]["current"])
        for row in packet["rows"]:
            self.assertEqual([[row["unit"]], []], [e["blocked"] for e in row["edits"]])

    def test_direction_reaches_the_editor_without_the_floor(self):
        for place, destination in (("受付の左隣", "で地下２階へ"), ("西口右手", "で８階へ"),
                                   ("正面玄関左手", "をご利用ください"), ("改札口の右側", "を使ってください")):
            text = "♿ "+place+"のエレベーター"+destination+"。"
            data = self.compare(text)
            self.assertIn(place, [text[slice(*r["place"])] for r in data["access_points"]])
            self.assertFalse(data["model"] or data["affected"])
            opposite = text.translate(str.maketrans("左右", "右左"))
            compare = inspect(text, opposite)["prose"]
            self.assertTrue(compare["hold"])
            self.assertEqual("changed", compare["status"])
            self.assertEqual([place], compare["places"]["source_print"])

    def test_dont_treat_a_goods_or_unavailable_lift_as_a_passenger_instruction(self):
        for text in ("入口右手のエレベーターで搬入してください。", "職員専用。入口左手のエレベーターで２階へ。",
                     "玄関左手のエレベーターをご利用くださいませんか？", "入口右手のエレベーターは使用できません。",
                     "出口右手のエレベーターを使う場合は連絡してください。", "受付の右手のエレベーターで3階へは行けません。",
                     "入口左手のエレベーター１号機をご利用ください。", "搬入出は入口左手のエレベーターをご利用ください。"):
            self.assertEqual([], list(lift_locations.find(text, (lift_locations.ENTRANCE,))), text)
