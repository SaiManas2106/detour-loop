from unittest import TestCase
from unittest.mock import patch

from tools.read_outage import read
import local_reader as local


class OutageCLITests(TestCase):
    @patch("local_reader._api", side_effect=AssertionError)
    def test_linear_keeps_independent_offsets_and_never_uses_ollama(self, api):
        text = "🚇 Lift AB09 is unavailable. Please use lift XY04 or XY05 to reach the concourse."
        r = read(text, "linear")
        self.assertEqual(r["recommended_ids"], ["XY04", "XY05"])
        self.assertFalse(r["failed"])
        for code, spans in r["source_spans"].items():
            for a, b in spans:
                self.assertEqual(text[a:b], code)
        api.assert_not_called()

    @patch("local_reader.identity", return_value={})
    @patch("local_reader._api", side_effect=local.LocalError())
    def test_llama_failure_has_no_substitute(self, api, identity):
        r = read("Take lift AAA-05 to the hall.", "llama")
        self.assertEqual(r["recommended_ids"], [])
        self.assertTrue(r["failed"])
        self.assertEqual(r["candidates"], {"AAA05": "FAILED"})
        self.assertEqual(api.call_count, 1)

    def test_validate(self):
        for text in ("", " ", "a"*16001):
            with self.assertRaises(ValueError):
                read(text, "linear")
        with self.assertRaises(ValueError):
            read("Take elevator 20.", "unknown")
