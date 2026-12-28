import unittest

import engine
from revisions import explain
from tools import revision_audit


class RevisionTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(id="1", modified=0, start=4, end=9, lift="20",
                        header="Lift 20", text="Use lift 21.", closed=11)

    def test_time_can_advance_without_a_new_version(self):
        rows = [self.row]
        for at, transition in [(4, "active"), (9, "elapsed"), (11, "withdrawn")]:
            details = explain(engine.snapshot(rows, at-1), engine.snapshot(rows, at))
            self.assertEqual(details[0]["state"], transition)
            self.assertNotIn("wording", details[0]["fields"])
            self.assertEqual("withdrawal" in details[0]["fields"], at == 11)

    def test_no_later_closure_or_text_in_the_explanation(self):
        rows = [self.row, dict(self.row, modified=8, text="Use a shuttle.", end=10)]
        before = engine.snapshot(rows, 5)
        self.assertEqual(explain(before, engine.snapshot(rows, 7)), [])
        delta = explain(before, engine.snapshot(rows, 8))
        self.assertEqual(delta[0]["fields"], ["wording", "window"])
        self.assertNotIn("shuttle", str(delta))
        self.assertNotIn("withdrawal", str(delta))

    def test_uncertain_sources_and_republication(self):
        first = engine.snapshot([self.row], 4)
        after = [dict(first[0], modified=6)]
        self.assertEqual(explain(first, after)[0]["fields"], ["metadata"])
        self.assertEqual(explain(first, after * 2)[0]["fields"], ["ambiguous"])
        self.assertEqual(explain(first, [])[0]["fields"], ["missing"])
        self.assertEqual(explain([], first)[0]["fields"], ["appeared"])

    def test_unresolved_schedules_are_never_confirmed_by_age(self):
        for start, end in ((4, None), (6, 3), (None, 0)):
            row = dict(self.row, start=start, end=end, closed=None)
            self.assertEqual(explain(engine.snapshot([row], 8), engine.snapshot([row], 90)), [])

    def test_reference_catches_changes_that_publication_only_misses(self):
        rows = {"8": [[1640995201, None, 1640995203, 1640995210, "22", 1, 1]]}
        changes = [r for r in revision_audit.oracle(rows) if r["state_change"]]
        self.assertEqual([(r["ps"], r["status"]) for r in changes],
                         [("scheduled", "active"), ("active", "elapsed")])
        self.assertTrue(all(r["prev"] == r["pub"] for r in changes))
