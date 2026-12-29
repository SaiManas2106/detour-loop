import unittest
from copy import deepcopy
import unicodedata

import assistance_review as reader
from tools import passage_check as check
from tools import read_outage


class LetterDirections(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def read(self, text):
        return reader.predict(text, self.weights)

    def test_letters_change_roles_without_changing_scores(self):
        for first, last in (("Ｔ", "Ｐ"), ("Ｚ", "Ｅ"), ("Q", "H")):
            text = (f"🚉 エレベーター【図:エレベーター{first}】で地下8階へ下りてください。\n"
                    f"{last}エレベータをご利用ください。")
            result = self.read(text)
            self.assertEqual(sorted(unicodedata.normalize("NFKC", x) for x in (first, last)), result["model"])
            previous = reader.predict_before_letters(text, self.weights)
            self.assertEqual(previous["scores"], result["scores"])
            for key in result["model"]:
                a, b = result["evidence"][key]
                self.assertEqual(key, unicodedata.normalize("NFKC", text[a:b]))
            self.assertEqual(set(result["model"])-set(previous["model"]), set(result.get("explicit_forms", {})))
            if first == "Ｔ":
                self.assertEqual({"caption", "label"}, set(result["explicit_forms"].values()))

    def test_caption_is_not_authority(self):
        for source in ("エレベーター【図:エレベーターＵ】", "出口Cエレベーターをご利用ください。",
                       "ゲート Ｗエレベータをご利用ください。", "第2出口Ａエレベータをご利用ください。",
                       "駅員専用のＰエレベータをご利用ください。", "工事中のＢエレベータをご利用ください。",
                       "Ｔエレベータをご利用ください？", "区画Ｑエレベータは廃止となりました。"):
            result = self.read(source)
            self.assertFalse(result["model"], source)
            self.assertFalse(result["affected"], source)

    def test_finnish_instructions_are_local_to_sentence(self):
        for word in ("Kulku", "Jatka", "Siirry"):
            source = f"Laituri 37 (N-hissi). {word} X-hissillä tai Z-hissillä. P-hissillä pääset asemalle."
            result = self.read(source)
            self.assertEqual(["P", "X", "Z"], result["model"])
            for key in result["model"]:
                a, b = result["evidence"][key]
                self.assertEqual(key, source[a:b])
        for source in ("Laiturille ei pääse A-hissillä.", "Kulku vain henkilökunnalle T-hissillä.",
                       "Jos hissi on suljettu, jatka X-hissillä.", "Kulku kadulle. H-hissillä.",
                       "Kulku AA-hissillä.", "Mene laiturille P-hissillä?"):
            self.assertFalse(self.read(source)["model"], source)

    def test_letter_order_stays_available_to_comparison(self):
        before = "Jatka H-hissillä. Siirry G-hissillä."
        after = "Jatka G-hissillä. Siirry H-hissillä."
        decision = reader.compare_draft(before, after, self.read(before), self.read(after))
        self.assertEqual("changed", decision["status"])
        self.assertTrue(decision["hold"])

    def test_status_is_distinct_from_movement(self):
        for t in ("Elevator 9 is down the hall.", "If elevator 9 is down, ask staff.",
                  "Lift K is down, but now fixed.", "Pエレベーターは廃止ではありません。"):
            self.assertFalse(self.read(t)["affected"], t)
        for t, key in (("Lift 07 is down. Use lift 07.", "07"), ("Elevator Q is down. Use elevator Q.", "Q"),
                       ("Ｗエレベータは廃止となりました。Ｗエレベータをご利用ください。", "W")):
            data = self.read(t)
            self.assertEqual([key], [r["id"] for r in data["conflicts"]], t)
            self.assertEqual([key], reader.compare(data, [key])["affected"])

    def test_location_is_never_an_identifier(self):
        text = "地下駐車場エレベーターをご利用ください。"
        data = read_outage.read(text, "copy")
        self.assertEqual([], data["recommended_ids"])
        self.assertIn("地下駐車場", data["descriptive_review"][0])

    def test_all_records_pair_with_observed_evidence(self):
        rows = check.audit.read("assistance-passages")
        old, revised = (check.audit.read("assistance-passages-" + v) for v in ("first", "retest"))
        self.assertEqual([], check.regional.lost(rows, old["results"], revised["results"]))
        for record, refs, locators, alerts in ((old, 6, 3, 1), (revised, 15, 4, 3)):
            counts = check.regional.measure(list(zip(rows, record["results"], strict=True)))
            self.assertEqual((refs, 0, alerts, 0),
                             tuple(counts[k] for k in ("correct", "extra", "warnings", "extra_affected")))
            self.assertEqual(locators, len(check.covered(rows, record["results"])))

    def test_opposite_directions_and_unchanged_controls(self):
        example = check.audit.read("assistance-passages-first")["kent"]
        totals = check.decisions(example)
        self.assertEqual(dict(changes=2, caught=2, controls=2, false=0), totals["desk"])
        self.assertEqual(0, totals["printed"]["caught"])
        malformed = deepcopy(example)
        malformed[-1] = malformed[0]
        with self.assertRaises(ValueError):
            check.decisions(malformed)
