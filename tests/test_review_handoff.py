from pathlib import Path
import tempfile
import unittest

from fact_desk import FactDesk
from review_handoff import handoff, render
from tools.fact_desk_run import prepare


class HandoffTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.desk = FactDesk(Path(tmp.name)/"book", mode="recorded", **prepare())
        self.addCleanup(self.desk.close)

    def test_multiple_sources_partial_restore_and_uncited_sibling(self):
        desk = self.desk
        self.assertFalse(handoff(desk))
        first = desk.review("N01")["facts"][0]
        desk.cite("N01.1", ["orchard10", "orchard08"], first["token"])
        desk.event("a", "orchard10", 0, False)
        desk.event("b", "orchard08", 0, False)
        job, = handoff(desk)
        first, sibling = job.facts
        self.assertEqual(first.unavailable, ("orchard08", "orchard10"))
        self.assertFalse(first.evidence)
        self.assertFalse(sibling.evidence)
        self.assertIn("Open / no citation yet", render([job]))
        self.assertNotIn(first.token, render([job]))
        desk.event("c", "orchard08", 1, True)
        partial, = handoff(desk)
        self.assertEqual(partial.facts[0].unavailable, ("orchard10",))
        self.assertNotIn("orchard08", render([partial]))
        desk.event("d", "orchard10", 1, True)
        both, = handoff(desk)
        self.assertFalse(both.facts[0].evidence)
        self.assertIn("awaiting editor confirmation", render([both]))
        with self.assertRaisesRegex(ValueError, "Stale"):
            desk.cite("N01.1", ["orchard10"], partial.facts[0].token)
        desk.cite("N01.1", ["orchard10"], both.facts[0].token)
        self.assertFalse(handoff(desk))
        self.assertEqual(desk.review("N01")["status"], "partial")

    def test_one_shared_line_reopens_both_facts_without_duplicate_jobs(self):
        desk = self.desk
        for part in desk.review("N01")["facts"]:
            desk.cite(part["id"], ["orchard10"], part["token"])
        for _ in range(2):
            desk.event("a", "orchard10", 0, False)
            job, = handoff(desk)
            self.assertTrue(all(x.state == "recheck" and not x.evidence for x in job.facts))
            self.assertEqual(render([job]).count("Recheck / withdrawn"), 2)
        desk.cite("N01.1", ["orchard08"], job.facts[0].token)
        latest, = handoff(desk)
        self.assertEqual(latest.facts[0].evidence, ("orchard08",))
        self.assertFalse(latest.facts[1].evidence)
