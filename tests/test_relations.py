import unittest

import assistance_review as reader
import lift_relations as rel
from notice_demo import inspect
from tools import relation_study as study


class RelationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def parse(self, text):
        return reader.predict(text, self.weights)

    def test_offsets_are_original_even_after_emoji_compatibility_and_prefixes(self):
        text = "♿️ ⑪ ＃Ｚ-０７ lift is unavailable. Use the #U-09 and #W-12 elevators."
        row = self.parse(text)
        self.assertEqual(["U09", "W12"], row["model"])
        self.assertEqual(["U-09", "W-12"], [text[slice(*row["evidence"][u])] for u in row["model"]])
        self.assertEqual(["Z07"], [m["id"] for m in row["affected"]])
        self.assertEqual("Ｚ-０７", text[slice(*row["affected"][0]["span"])])

    def test_different_orders_and_language_cues(self):
        for text, closed, advised in (
            ("Out of service\nThe #14 and #17 lifts\nTake the #24 elevator.", ["14", "17"], ["24"]),
            ("Die Aufzüge #3 und #4 sind außer Betrieb. Nutzen Sie die Aufzüge #6 und #7.", ["3","4"], ["6","7"]),
            ("L’ascenseur n°17 sera hors service. Veuillez prendre les ascenseurs #18 et #20.", ["17"], ["18","20"]),
            ("승강기 안내\nF1·H2호기로 갈아타고 6층까지 이동하세요.", [], ["F1", "H2"]),
            ("Q・T のエレベーターが使用できません。", ["Q", "T"], []),
        ):
            with self.subTest(text=text):
                self.assertEqual([advised, closed], study.project(self.parse(text)))

    def test_masks_are_invariant_to_codes_and_positions(self):
        roles = []
        for bank in ("#41 and #47 elevators", "elevators #T17 and #T09", "#61 and #73 lifts"):
            sample = "The "+bank+" are available for public use."
            mention, = list(rel.analyze(sample))
            self.assertEqual(2, len(mention[0].units))
            roles.append(mention[2])
        self.assertEqual(1, len(set(roles)))
        self.assertEqual("offer", rel.classify(roles[0]))
        self.assertEqual("other", rel.classify(roles[0], [{} for _ in rel.ROLES]))

    def test_incomplete_or_ambiguous_evidence_never_justifies_an_offer(self):
        for notice in (
            "The #3 lift is not closed. The #6 elevator is open to customers.",
            "Lift #3 has reopened. The #6 elevator is in service for public use.",
            "Platform #8 elevator is out of service. Use platform #13 elevator.",
            "No passenger access. Use #1 elevator.",
            "Lift #5 is closed. The #7 elevator is in service for staff only.",
            "Do not use the #14 and #17 lifts.",
            "If the #8 and #13 elevators are unavailable, please call.",
        ):
            with self.subTest(notice=notice):
                row = self.parse(notice)
                self.assertFalse(row["model"])
                self.assertFalse(row.get("offered_units"))

    def test_offer_is_not_authorization_and_closed_id_has_priority(self):
        source = "The #31 elevator is out of service. The #42 and #43 lifts are in service for passenger use."
        for code, result in (("42", "listed"), ("43", "listed"), ("51", "unlisted"), ("31", None)):
            output = inspect(source, "Use lift "+code+".")["prose"]
            self.assertTrue(output["hold"])
            self.assertEqual(result, output.get("offer_check"))
            self.assertEqual(["31"] if code=="31" else [], output["blocked"])

    def test_most_specific_location_and_editor_actions(self):
        source = ("The lifts on the north side are out of service. "
                  "The lifts on the west side are now available for passengers.")
        for phrase, result in ((" on the west side", "same_place"), (" on the north side", "different_place"),
                               ("", "missing_place")):
            out = inspect(source, "Take the lifts"+phrase+".")
            self.assertTrue(out["prose"]["hold"])
            self.assertEqual(result, out["prose"].get("offer_check"))
            self.assertEqual(["west side"], [source[slice(*m["place"])] for m in out["access_points"]])

    def test_repeated_id_preserves_separate_conflict(self):
        out = self.parse("The #09 and #07 lifts are closed. Use the #09 elevator.")
        self.assertEqual(["09"], out["model"])
        self.assertEqual(["09"], [hit["id"] for hit in out["conflicts"]])

    def test_negative_section_ends_at_new_passenger_header(self):
        out = self.parse("Staff only\nUse the #19 and #25 elevators.\nPassengers\nTake the #73 lift.")
        self.assertEqual(["73"], out["model"])

    def test_metrics_keep_lost_links_visible_despite_unchanged_totals(self):
        output = study.statistics([[[["1", "2"], None], [["1"], []], [["2"], []]]])
        self.assertEqual((1,1), (output["passenger"]["lost"], output["passenger"]["gained"]))
        self.assertEqual(0, output["affected"]["n"])
