import json
import unittest
from unittest.mock import patch

from tools import fact_desk_audit as desk, fact_desk_reader as reader, practice_desk


class ReplayTests(unittest.TestCase):
    def test_receipt_recounts(self):
        results, resumed = desk.audit()
        self.assertEqual(results, {"text": [2, 2, 5], "combined": [3, 2, 6], "meaning": [2, 4, 8]})
        self.assertEqual(resumed["reused"], 12)
        self.assertEqual(len(resumed["blocked"]), 2)

    def test_reader_is_offline_and_cannot_reinstate_a_source(self):
        saved = json.loads((desk.ROOT / "data/fact-desk-readings.json").read_bytes())
        with patch("tools.fact_desk_reader.read_all", side_effect=AssertionError):
            self.assertEqual(reader.exercise(saved=saved), saved)
        from collections import Counter
        actions = [saved[f"{k}.{i}"]["candidate"] for k in desk.FACTS for i in (1, 2)]
        self.assertEqual(Counter(a["status"] for a in actions), {"inspect": 4, "ask": 3, "abstain": 1})
        expected = [line for lines in desk.FACTS.values() for line in lines]
        self.assertTrue(all(a["line"] in (None, ref) for a, ref in zip(actions, expected, strict=True)))
        self.assertEqual(saved["N49"]["N49.1"], {"state": "recheck", "evidence": []})
        with self.assertRaises(ValueError):
            reader.compare("New question?", {"a": "Other source"}, saved=saved["N49.1"])

    def test_source_change_during_inference_invalidates_both_proposals(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "edition"
            data = desk.replay(path)
            with desk.FactDesk(path, mode="recorded", **data) as book:
                def interrupted(*_):
                    book.event("during", "orchard08", 0, False)
                    return {}
                with patch.object(reader, "compare", side_effect=interrupted):
                    with self.assertRaisesRegex(ValueError, "changed during inference"):
                        reader.inspect(book, "N01")
                self.assertEqual(book.review("N01")["status"], "open")

    def test_editor_can_defer_or_find_the_overlooked_expiry(self):
        for choices, status in [(["", ""], "open"), (["orchard10", ""], "partial"),
                                (["m01", "*", "orchard10", "orchard08"], "complete")]:
            with patch("pinecone_gateway._request", side_effect=AssertionError):
                v, _ = practice_desk.practice("N01", lambda _: choices.pop(0), lambda _: None)
            self.assertEqual(v["status"], status)
            self.assertFalse(choices)

    def test_restored_entrance_must_be_reviewed_independently_for_each_use(self):
        v, pending = practice_desk.practice("N49", lambda _: "m01", lambda _: None)
        self.assertEqual(v["status"], "complete")
        self.assertEqual(v["facts"][1]["evidence"], ["m06"])
        self.assertEqual(pending, {"N53.1": []})
        v, pending = practice_desk.practice("N53", lambda _: "", lambda _: None)
        self.assertEqual(v["status"], "recheck")
        self.assertEqual(v["facts"][1]["evidence"], ["m04"])
        self.assertEqual(set(pending), {"N49.1", "N53.1"})
