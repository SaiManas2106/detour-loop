"""Exercise the stateful editor desk with real temporary SQLite and no network."""

import contextlib
from io import StringIO
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import desk
import engine


class DeskTests(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(root) / "state" / "test.sqlite"
        self.enterContext(patch.dict(os.environ, {"DETOUR_PINECONE": ""}))
        self.search = self.enterContext(patch.object(desk.gateway, "search", autospec=True))
        self.search.return_value = [{"id": "m05", "score": 0.02,
                                     "ranks": {"bm25": None, "semantic": 1}}]
        self.desk = desk.Desk(self.path)

    def dump(self):
        with contextlib.closing(self.desk.connect()) as db:
            return "\n".join(db.iterdump())

    def test_decisions_survive_restart_and_apply_only_to_the_reviewed_version(self):
        first = self.desk.run("maverick", 1)
        self.assertFalse(first["checked"])
        decision = {"version": first["version"], "checked": True}
        self.assertTrue(self.desk.run("maverick", 1, decision=decision)["checked"])
        reopened = desk.Desk(self.path)
        self.assertTrue(reopened.run("maverick", 1)["checked"])
        self.assertFalse(reopened.run("assembly", 1)["checked"])
        revised = reopened.run("maverick", 3)
        self.assertEqual(revised["status"], "updated")
        self.assertNotEqual(first["version"], revised["version"])
        self.assertFalse(revised["checked"])
        with self.assertRaises(ValueError):
            reopened.run("maverick", 3, decision=decision)
        self.assertFalse(reopened.run("maverick", 3)["checked"])
        self.assertTrue(reopened.run("maverick", 1)["checked"])
        decision["checked"] = False
        self.assertFalse(reopened.run("maverick", 1, decision=decision)["checked"])
        self.assertFalse(desk.Desk(self.path).run("maverick", 1)["checked"])
        self.search.assert_not_called()

    def test_invalid_or_mixed_drafts_never_change_a_saved_decision(self):
        state = self.desk.run("maverick", 1)
        decision = {"version": state["version"], "checked": True}
        before = self.dump()
        for text in ("", " ", "x"*1601, 123, "Use lift 966."):
            with self.assertRaises(ValueError):
                self.desk.run("maverick", 1, decision=decision, custom=text)
            self.assertEqual(self.dump(), before)
        self.desk.run("maverick", 1, decision=decision)
        before = self.dump()
        with self.assertRaises(ValueError):
            self.desk.run("maverick", 1, decision={**decision, "checked":False}, custom="Another copy")
        self.assertEqual(self.dump(), before)
        with patch.dict(os.environ, {"DETOUR_PINECONE": "hybrid"}):
            with self.assertRaises(ValueError):
                self.desk.run("assembly", 0, custom=" ")
        self.search.assert_not_called()
        self.assertEqual(self.dump(), before)

    def test_temporary_copy_cannot_inherit_or_undo_a_saved_review(self):
        state = self.desk.run("maverick", 1)
        self.desk.run("maverick", 1, decision={"version":state["version"], "checked":True})
        draft = self.desk.run("maverick", 1, custom="Use elevator 966.")
        self.assertFalse(draft["checked"])
        self.assertIsNone(draft["version"])
        self.assertEqual(draft["custom"][0]["action"], "hold")
        with self.assertRaises(ValueError):
            self.desk.run("maverick", 1, decision={"version":draft["version"], "checked":False})
        self.assertTrue(desk.Desk(self.path).run("maverick", 1)["checked"])

    def test_rewind_after_update_hides_future_advice_and_decisions(self):
        latest = self.desk.run("maverick", 3)
        self.assertIn("Wood Island", latest["revision"])
        self.desk.run("maverick", 3, decision={"version": latest["version"], "checked": True})
        for step, status in ((2, "unknown"), (1, "loop"), (0, "limited")):
            earlier = self.desk.run("maverick", step)
            self.assertEqual(earlier["status"], status)
            self.assertFalse(earlier["checked"])
            self.assertIsNone(earlier["revision"])
            encoded = json.dumps(earlier).lower()
            self.assertNotIn("wood island", encoded)
            self.assertNotIn("shuttle", encoded)
            self.assertNotIn(latest["version"], encoded)
        self.assertEqual([x["id"] for x in earlier["notices"]], ["695483"])

    def test_all_station_timelines_remain_isolated_in_reverse_order(self):
        for station, scenario in engine.CASES.items():
            times = scenario["times"]
            for step in reversed(range(len(times))):
                with self.subTest(station=station, step=step):
                    state = self.desk.run(station, step)
                    self.assertEqual(state["at"], times[step])
                    self.assertEqual([x["at"] for x in state["events"]], times[:step + 1])
                    self.assertEqual({d["station"] for d in state["drafts"]}, {station})
                    for notice in state["notices"]:
                        self.assertEqual(notice["station"], station)
                        self.assertLessEqual(notice["modified"], times[step])
                        if notice["closed"] is not None:
                            self.assertLessEqual(notice["closed"], times[step])
        self.search.assert_not_called()

    def test_private_copy_is_never_sent_or_persisted(self):
        os.environ["DETOUR_PINECONE"] = "hybrid"
        marker = "private-editor-sentinel"
        state = self.desk.run("maverick", 1, custom=f"Use elevator 966. {marker}")
        self.assertEqual([row["action"] for row in state["custom"]], ["hold", "unchanged"])
        self.assertTrue(all(row["retrieval"] is None for row in state["custom"]))
        expected = " ".join(n["header"] for n in state["notices"] if n["state"] == "active")
        self.search.assert_called_once_with(expected, "maverick")
        self.assertNotIn(marker, repr(self.search.call_args_list))
        self.assertNotIn(marker, self.dump())
        self.assertNotIn("custom", desk.Desk(self.path).run("maverick", 1))

    def test_cache_survives_restart_and_separates_modes_and_queries(self):
        os.environ["DETOUR_PINECONE"] = "hybrid"
        first = self.desk.run("maverick", 1)
        self.assertEqual(first["connector"], "connected")
        hit = next(d for d in first["drafts"] if d["id"] == "m05")
        self.assertEqual(hit["action"], "candidate")
        self.assertEqual(hit["retrieval"]["ranks"]["semantic"], 1)
        replay = desk.Desk(self.path).run("maverick", 1)
        self.assertEqual(replay["connector"], "cached")
        self.assertEqual(first["version"], replay["version"])
        self.assertEqual(first["drafts"], replay["drafts"])
        self.assertEqual(self.search.call_count, 1)
        self.assertEqual(self.desk.run("maverick", 0)["connector"], "connected")
        self.assertNotEqual(self.search.call_args_list[0].args[0], self.search.call_args_list[1].args[0])
        os.environ["DETOUR_PINECONE"] = "bm25"
        self.assertEqual(self.desk.run("maverick", 1)["connector"], "connected")
        self.assertEqual(self.search.call_count, 3)
        os.environ["DETOUR_PINECONE"] = ""
        local = self.desk.run("maverick", 1)
        self.assertEqual(local["connector"], "local")
        self.assertTrue(all(d["retrieval"] is None for d in local["drafts"]))
        self.assertEqual(self.search.call_count, 3)

    def test_expired_evidence_never_triggers_a_remote_query(self):
        os.environ["DETOUR_PINECONE"] = "hybrid"
        result = self.desk.run("maverick", 2)
        self.assertEqual(result["connector"], "idle")
        self.assertEqual(result["status"], "unknown")
        self.search.assert_not_called()

    def test_connector_failure_is_redacted_preserves_holds_and_allows_recheck(self):
        os.environ["DETOUR_PINECONE"] = "hybrid"
        sentinel = "sensitive-provider-error-sentinel"
        self.search.side_effect = [desk.gateway.GatewayError(sentinel), [], self.search.return_value]
        output = StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            failed = self.desk.run("maverick", 1)
            empty = self.desk.run("maverick", 1)
            retry = self.desk.run("maverick", 1)
        self.assertEqual([x["connector"] for x in (failed, empty, retry)],
                         ["unavailable", "empty", "connected"])
        self.assertEqual(self.search.call_count, 3)
        for state in (failed, empty, retry):
            self.assertEqual(state["status"], "loop")
            self.assertIn("m03", {d["id"] for d in state["drafts"] if d["action"] == "hold"})
            self.assertNotIn(sentinel, json.dumps(state))
        self.assertNotIn(sentinel, output.getvalue())
        self.assertNotIn(sentinel, self.dump())
        self.assertNotEqual(failed["version"], retry["version"])
        self.assertEqual(self.desk.run("maverick", 1)["connector"], "cached")
        self.assertEqual(self.search.call_count, 3)

    def test_invalid_inputs_and_stale_review_errors_omit_user_values(self):
        private = "private-error-sentinel"
        for args in [
            {"station": private, "step": 0}, {"station": "maverick", "step": True},
            {"station": "maverick", "step": -1}, {"station": "maverick", "step": 4},
            {"station": "maverick", "step": 1, "custom": private * 100},
            {"station": "maverick", "step": 1, "decision": {"version": private, "checked": True}},
        ]:
            with self.assertRaises(ValueError) as error:
                self.desk.run(**args)
            self.assertNotIn(private, str(error.exception))
        self.assertNotIn(private, self.dump())
        self.search.assert_not_called()

    def test_batch_never_treats_search_rank_or_elapsed_time_as_a_hold(self):
        os.environ["DETOUR_PINECONE"] = "hybrid"
        stream = self.desk.batch(include_ranks=True)
        next(stream)
        loop, elapsed = next(stream), next(stream)
        self.assertEqual(loop["held"], ["m01", "m03"])
        self.assertEqual(loop["suggestions"], ["m05"])
        self.assertEqual(loop["hits"][0]["id"], "m05")
        self.assertEqual(elapsed["held"], [])
        self.assertEqual(elapsed["recheck"], ["m01", "m03"])
        self.assertEqual(elapsed["hits"], [])

    def test_watchlist_replay_is_idempotent_and_resets_previous_per_station(self):
        first = list(self.desk.batch())
        self.assertEqual(first, list(desk.Desk(self.path).batch()))
        for station, config in engine.CASES.items():
            events = [row for row in first if row["station"] == station]
            self.assertEqual([e["at"] for e in events], config["times"])
            self.assertEqual([e["previous"] for e in events], [None] + [e["status"] for e in events[:-1]])
        with contextlib.closing(self.desk.connect()) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM reviews").fetchone()[0], len(first))
        self.search.assert_not_called()


if __name__ == "__main__":
    unittest.main()
