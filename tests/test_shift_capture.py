"""New questions and scripted uses are separate. Never contact Pinecone here."""
from copy import deepcopy
from pathlib import Path
import tempfile
from unittest import TestCase
from unittest.mock import patch

from tools import shift_audit as audit, shift_capture as capture


def fixture(question, pool, source):
    return [dict(id=key, score=1/i, ranks=dict(bm25=i, semantic=len(pool)+1-i))
            for i, key in enumerate(sorted(pool), 1)]


class ShiftTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle, cls.key = audit.locked()

    def test_refuse_recycled_question_pair_and_labels_in_bundle(self):
        old = audit.previous()
        changed = deepcopy(self.bundle)
        changed["questions"]["N03"]["query"] = old[0]["query"].upper() + "?!"
        with self.assertRaisesRegex(ValueError, "Repeated question"):
            audit.check_split(changed, self.key, old)
        with self.assertRaisesRegex(ValueError, "Repeated evidence pair"):
            audit.check_split(self.bundle, dict(self.key, N49=["m01", "m03"]), old)
        changed = deepcopy(self.bundle)
        changed["questions"]["N03"]["expected"] = []
        with self.assertRaises(ValueError):
            capture.validate(changed)

    def test_bounded_input_only_run_and_cold_reuse(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "book.sqlite"
            requests = []

            def stub(q, docs, source):
                self.assertEqual(set(q), {"id", "query", "station"})
                self.assertTrue(all(set(d) == {"id", "text", "station"} for d in docs.values()))
                requests.append(q["id"])
                return fixture(q, docs, source)

            hits = capture.collect(path, self.bundle, "recorded", stub)
            self.assertEqual(len(requests), 60)
            self.assertEqual(set(requests), self.key.keys())
            with self.assertRaises(ValueError):
                capture.collect(path, self.bundle, "recorded", stub)
            with patch.object(capture.gateway, "_request", side_effect=AssertionError):
                resume = capture.resume(path, self.bundle, "recorded")
            self.assertEqual(resume["reused"], 60)
            self.assertEqual(resume["trials"]["m01"]["reopened"], ["phone", "poster"])
            self.assertEqual(resume["trials"]["m06"]["reopened"], [])
            self.assertEqual(resume["trials"]["m03"]["stale"], 1)
            totals = audit.compare(self.bundle, hits, self.key)
            self.assertEqual(totals["overall"]["meaning"]["absent_lines"], 40)
            self.assertEqual(totals["orders"], audit.compare(self.bundle, hits, dict.fromkeys(hits, []))["orders"])
            hits.pop("N03")
            with self.assertRaises(ValueError):
                audit.compare(self.bundle, hits, self.key)

    def test_incomplete_or_failed_lookup_stops(self):
        with tempfile.TemporaryDirectory() as work:
            with patch.object(capture, "lookup", side_effect=capture.gateway.GatewayError("Unavailable")) as lookup:
                with self.assertRaises(capture.gateway.GatewayError):
                    capture.collect(Path(work)/"private.sqlite", self.bundle, "recorded", lookup)
                lookup.assert_called_once()

    def test_partial_is_not_complete_and_missing_topic_costs_two_slots(self):
        ids = {"a": ["x", "y"], "b": [], "c": ["z"]}
        orders = {k: dict.fromkeys(audit.METHODS, ["x", "z"]) for k in ids}
        orders["a"]["meaning"] = ["y", "x"]
        orders["c"]["meaning"] = ["y", "x"]
        report = audit.grade(orders, ids)
        self.assertEqual(report["meaning"]["won"], ["a"])
        self.assertEqual(report["meaning"]["lost"], ["c"])
        self.assertEqual(report["local"]["absent_lines"], 2)
        self.assertEqual(report["local"]["pair"], 0)
