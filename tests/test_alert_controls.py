from collections import Counter
import json
from unittest import TestCase

from tools import alert_search as screen, alert_controls as controls


class ScreenTests(TestCase):
    def test_denominators_include_failed_and_empty_feeds(self):
        manifest = controls.locked()
        self.assertEqual(screen.summary(manifest),
                         dict(entities=5476, alerts=5476, distinct_texts=3440, selected=69))
        feeds = manifest["feeds"]
        self.assertEqual([r["id"] for r in feeds if r.get("failure") == 403], ["mdb-1423"])
        self.assertEqual([r["id"] for r in feeds if r.get("alerts") == 0], ["mdb-2384", "mdb-2613"])
        self.assertFalse(set(screen.IDS).intersection(screen.first.IDS))
        self.assertEqual(Counter(r["feed"] for r in manifest["cases"]),
                         {r["id"]: r["selected"] for r in feeds if r.get("selected")})

    def test_translations_effect_and_duplicates(self):
        variants = [("a", "OTHER_EFFECT", ["Platform 1", "Awaria windy"]),
                    ("b", "ACCESSIBILITY_ISSUE", ["Travaux"]),
                    ("c", "OTHER_EFFECT", ["Platform 1"])]
        self.assertEqual(screen.screen(variants), (3, [("a", variants[0][2]), ("b", ["Travaux"])]))
        for bad in (variants[0], ("d", "OTHER_EFFECT", [])):
            with self.assertRaises(ValueError):
                screen.screen(variants + [bad])

    def test_new_passenger_wording_requires_label_review(self):
        with self.assertRaises(ValueError):
            screen.family("mdb-3472", "elevator_station_02",
                          "1 ascenseur hors service — Quai\nUtilisez l’ascenseur 5.")


class SupplementTests(TestCase):
    def setUp(self):
        self.cases = controls.locked()["cases"]
        self.result = json.loads(controls.RESULT.read_bytes())

    def test_location_coverage_preserves_whole_phrase(self):
        self.assertTrue(controls.covers([[2, 20]], [5, 13]))
        self.assertTrue(controls.covers([[5, 13]], [5, 13]))
        self.assertFalse(controls.covers([[2, 7], [7, 18]], [5, 13]))
        self.assertFalse(controls.covers([[6, 13]], [5, 13]))

    def test_reference_groups_and_first_readings(self):
        counts = controls.recount(self.cases, self.result)
        for version in ("before", "current"):
            groups = {"count-single": 44, "count-all": 13, "count-multiple": 10,
                      "known-spui": 1, "shared-eastbound": 1}
            for name, n in groups.items():
                row = counts[name, version]
                self.assertEqual((row["alerts"], row["passenger"], row["affected"]), (n, 0, 0))
                self.assertEqual(row["places"], 0)
                self.assertEqual(row["highlights"], int(name == "shared-eastbound"))
            for group in screen.LANDMARK:
                self.assertEqual(counts[group, version]["highlights_cover"], int(group == "shared-eastbound"))
                self.assertEqual(counts[group, version]["places_cover"], 0)

    def test_incomplete_pairs_and_repeated_case_cannot_pass(self):
        with self.assertRaises(ValueError):
            controls.recount(self.cases[:-1] + self.cases[:1], self.result)
        key = self.cases[0]["digest"]
        self.result[key].pop("current")
        with self.assertRaises(ValueError):
            controls.recount(self.cases, self.result)

    def test_extra_ids_are_counted_even_if_the_other_reader_stays_empty(self):
        case = self.cases[0]
        self.result[case["digest"]]["current"].update(passenger=["271", "542"], affected=["1"])
        counts = controls.recount(self.cases, self.result)
        self.assertEqual(counts[case["family"], "current"]["passenger"], 2)
        self.assertEqual(counts[case["family"], "current"]["affected"], 1)
        self.assertEqual(counts[case["family"], "before"]["passenger"], 0)
