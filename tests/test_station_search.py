import os
import unittest
from unittest.mock import patch

import station_search
from tools import wide_capture, wide_eval


class StationTests(unittest.TestCase):
    def pick(self, query, *text):
        docs = {str(i): dict(station="sample", text=v) for i, v in enumerate(text)}
        return [r["id"] for r in station_search.select(query, docs, [{"id": k} for k in docs])]

    def test_code_identity(self):
        rows = ("Take lift 4B to Crane Street.", "Use elevator 4A to reach Crane Street.")
        self.assertEqual(self.pick("Where is lift 4A?", *rows), ["1"])
        self.assertEqual(self.pick("Where is lift 4C?", *rows), [])

    def test_cannot_invent_a_link(self):
        self.assertEqual(self.pick("Which lift connects between the toilet and the platform?",
                                   "The platform toilet is accessible.",
                                   "Take lift K to the park."), [])

    def test_details_need_support(self):
        for question in ("How wide is lift 4A?", "When will lift 4A reopen?",
                         "What is the capacity of lift 4A?"):
            self.assertEqual(self.pick(question, "Lift 4A is out of service.",
                                       "The cafe opens at 9 am."), [])

    def test_two_directions_one_route(self):
        self.assertEqual(self.pick("List the stops for both directions of route 18",
                                   "Route 18 stops at West Road.",
                                   "Route 9 stops at Eagle Road.",
                                   "Route 18 stops at East Road."), ["0", "2"])

    def test_cannot_mix_stations(self):
        docs = {"1": dict(station="a", text="East"), "2": dict(station="b", text="West")}
        with self.assertRaises(ValueError):
            station_search.select("East", docs, [{"id": "1"}, {"id": "2"}])

    def test_incomplete_listing_rejected(self):
        with self.assertRaises(ValueError):
            wide_eval.predict("East", {}, [])

    def test_ranker_cannot_see_keys_or_explanations(self):
        docs, _, _ = wide_capture.load("dev")
        pool = {k: v for k, v in docs.items() if v["station"] == "elm"}
        hits = [dict(id=k, ranks={"bm25": None, "semantic": i}) for i, k in enumerate(pool, 1)]
        with patch.object(station_search, "select", return_value=[]) as select:
            wide_eval.predict("gate", pool, hits)
            for args, kwargs in select.call_args_list:
                self.assertEqual(args[0], "gate")
                self.assertFalse(kwargs)
                for d in args[1].values():
                    self.assertEqual(set(d), {"id", "text", "station"})
                for h in args[2]:
                    self.assertTrue(set(h) <= {"id", "ranks", "score"})

    def test_no_upload_on_missing_batch(self):
        with patch.dict(os.environ, DETOUR_PINECONE="hybrid"), \
                patch.object(wide_capture.gateway, "_request") as send, \
                patch.object(wide_capture, "load", side_effect=[({}, [], "v1"), ValueError()]):
            with self.assertRaises(ValueError):
                wide_capture.seed()
            send.assert_not_called()


if __name__ == "__main__":
    unittest.main()
