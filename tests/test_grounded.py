from unittest import TestCase
from unittest.mock import patch

import grounded_reader as reader
import local_reader as local


class GroundedTests(TestCase):
    @patch("local_reader._api")
    def test_no_candidate_no_inference(self, api):
        self.assertEqual(reader.infer("Take the elevator to level 5.")["votes"], {})
        api.assert_not_called()

    def test_repeated_code_one_vote_and_checked_offsets(self):
        text = "Lift 5 is closed. Use lift 09 instead. Take lift 09."
        spans = reader.inventory(text)
        self.assertEqual(list(spans), ["09", "5"])
        for code, (i, end) in spans.items():
            self.assertEqual(text[i:end], code)
        for votes in ({"09": "USE"}, {"09": "USE", "5": "OTHER", "7": "USE"},
                      {"09": "UNKNOWN", "5": "OTHER"}):
            with self.assertRaises(ValueError):
                reader.decide(text, votes)
        self.assertEqual(reader.decide(text, {"09": "OTHER", "5": "USE"})["combined"], ["09"])

    @patch("local_reader._api", side_effect=local.LocalError())
    def test_failed_calls_keep_rule_ids(self, api):
        r = reader.infer("Use elevators 2 and 3. Take elevator 2.")
        self.assertTrue(r["failure"])
        self.assertEqual(r["model"], [])
        self.assertEqual(r["combined"], ["2", "3"])
        self.assertEqual(api.call_count, 2)

    @patch("local_reader._api")
    def test_unrelated_response_is_never_an_id(self, api):
        api.return_value = dict(done=True, done_reason="stop", model=local.MODEL,
                                message={"content": '{"ids":["BLUFF"]}'}, prompt_eval_count=123)
        r = reader.infer("Lift 3 Platform 2 - Status: In service")
        self.assertTrue(r["failure"])
        self.assertEqual(r["combined"], [])
        self.assertEqual(api.call_args.args[1]["format"], reader.SCHEMA)
