import unittest

import engine
from tools.workload import snapshots, compare


class WorkloadTest(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(id="x", lift="12", start=1, end=4, modified=1, text="Use lift 14."),
                     dict(id="y", lift="14", start=2, end=6, modified=2, text="Use lift 12.")]

    def test_expired_evidence_is_never_reused(self):
        reader = engine.InstructionCache()
        batch = [(t, self.rows) for t in (1, 2, 3, 4)]
        states = [engine.inspect(rows, t, reader=reader)["status"] for t, rows in batch]
        self.assertEqual(states, ["limited", "loop", "loop", "unknown"])
        counts, _ = compare(batch, 2)
        self.assertEqual((counts["parses"], counts["reused"]), (2, 4))

    def test_text_source_header_and_policy_invalidate(self):
        cache = engine.InstructionCache()
        row = dict(lift="12", text="", header="Use lift 14.")
        self.assertEqual(list(cache(row, False)), [])
        first = list(cache(row))
        self.assertEqual(first[0]["to"], "14")
        first[0]["to"] = "xx"
        self.assertEqual(list(cache(row))[0]["to"], "14")
        self.assertEqual(list(cache(dict(row, header="Use lift 19.")))[0]["to"], "19")
        self.assertEqual(list(cache(dict(row, text="Do not use lift 14."))), [])
        list(cache(dict(row, lift="20")))
        self.assertEqual(cache.stats().misses, 5)

    def test_bound_and_correctness_after_eviction(self):
        cache = engine.InstructionCache(1)
        for row in self.rows + self.rows:
            self.assertEqual(list(cache(row)), list(engine.instructions(row)))
        self.assertEqual((cache.stats().hits, cache.stats().currsize), (0, 1))
        with self.assertRaises(ValueError):
            engine.InstructionCache(0)

    def test_older_text_cannot_survive_a_revision(self):
        def row(at, lift="12", closed=None, effect="ELEVATOR_CLOSURE"):
            return ("x", at, effect, closed, 0, None, lift, "Elevator 12", "Use lift 14.", 1)
        events = [row(1, closed=3), row(4, "19"), row(5), row(6, effect="UNKNOWN")]
        checks = list(snapshots(events, range(7)))
        self.assertEqual([len(x) for _, x in checks], [0, 1, 1, 0, 0, 1, 0])
        self.assertIsNone(engine.inspect(checks[1][1], 1)["notices"][0]["closed"])
