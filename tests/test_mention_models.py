import unittest
from unittest.mock import patch

import local_reader as local
import mention_llama as ml
from outage_mentions import mentions
from tools.read_outage import read


class MentionTest(unittest.TestCase):
    def test_role_changes(self):
        for text, expected in (
                ("Use Lift B instead of lift A.", ["B"]),
                ("Use lift 3 while lift 8 is closed.", ["3"]),
                ("Elevator 8 has returned to service.", []),
                ("Do not use elevator 4.", []),
                ("Take lifts 04 or 05.", ["04", "05"]),
                ("Use Elevator Two.", ["TWO"]),
                ("Take the R2 elevator.", ["R2"]),
                ("Take the stairs to platform 4.", [])):
            with self.subTest(text=text):
                self.assertEqual(read(text, "mention-linear")["recommended_ids"], expected)

    def test_offsets(self):
        text = "⚠ Use the K-11 elevator. Take lifts 04 or 05."
        spans = read(text, "mention-linear")["source_spans"]
        self.assertEqual({key: text[a:b] for key, ((a, b),) in spans.items()},
                         {"K11": "K-11", "04": "04", "05": "05"})

    def test_non_assets(self):
        self.assertFalse(list(mentions("Follow the platform 2 lift to exit B.")))

    @patch.object(local, "identity")
    @patch.object(ml, "classify", side_effect=["OTHER", "USE"])
    def test_votes_and_repeated_questions(self, classify, identity):
        result = read("Lift B is working. Take lift B. Take lift C.", "mention-llama")
        self.assertEqual(result["recommended_ids"], ["B", "C"])
        self.assertEqual(result["candidates"], {"B": ["OTHER", "USE"], "C": ["USE"]})
        self.assertEqual(classify.call_count, 2)
        identity.assert_called_once()

    @patch.object(local, "identity")
    @patch.object(ml, "classify", side_effect=local.LocalError())
    def test_no_fallback(self, classify, identity):
        result = read("Take lift 3.", "mention-llama")
        self.assertTrue(result["failed"])
        self.assertEqual(result["recommended_ids"], [])

    @patch.object(local, "_api", return_value={"done": False})
    def test_bad_reply(self, api):
        with self.assertRaises(local.LocalError):
            ml.classify("Use Lift X")

    def test_limits(self):
        for text in ("", "a" * 16001):
            with self.assertRaises(ValueError):
                list(mentions(text))
