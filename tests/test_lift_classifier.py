from unittest import TestCase
from unittest.mock import patch
import json

import lift_classifier as model


class ClassifierTests(TestCase):
    def setUp(self):
        self.weights = json.loads(model.WEIGHTS.read_bytes())["weights"]

    def test_device_only_and_no_desk_fallback(self):
        with patch("local_reader._api", side_effect=AssertionError), patch("language.references", side_effect=AssertionError):
            text = "Lift 8 is closed. Use lifts 03 or 04 to board."
            p = model.predict(text, self.weights)
            self.assertEqual(p["model"], ["03", "04"])
            self.assertEqual(set(p["evidence"]), {"8", "03", "04"})
            for code, (a, b) in p["evidence"].items():
                self.assertEqual(text[a:b], code)
            self.assertEqual(model.predict(text, {"bias": -4})["model"], [])
            self.assertEqual(model.predict(text, {"bias": 4})["model"], ["03", "04", "8"])

    def test_number_permutations_preserve_scores(self):
        a = model.predict("Take lift 13 instead of lift 11.", self.weights)
        b = model.predict("Take lift 19 instead of lift 16.", self.weights)
        self.assertEqual(list(a["scores"].values()), list(b["scores"].values()))

    def test_missing_and_repeated_candidates(self):
        self.assertEqual(model.predict("Take the elevator to level 9.", self.weights)["model"], [])
        self.assertEqual(model.predict("Take lift 69. Take lift 69.", self.weights)["model"], ["69"])
