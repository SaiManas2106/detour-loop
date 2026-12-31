"""Check a continuous watch independently of the four-step desk and the hosted tour."""
from contextlib import closing
from pathlib import Path
import tempfile
from unittest import TestCase
from unittest.mock import patch

import desk
import engine
from tools import watch_rehearsal as audit
from watch import LocalWatch


def choose(state, checked=True):
    return dict(version=state["version"], checked=checked)


class MarkTests(TestCase):
    def setUp(self):
        self.enterContext(patch.object(desk.gateway, "search", side_effect=AssertionError("network")))
        self.path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "marks.sqlite"
        self.station = "maverick"
        self.at = engine.CASES[self.station]["times"][1]
        self.watch = self.enterContext(closing(LocalWatch(self.path)))
        self.initial = self.watch.check(self.station, self.at)
        self.due = self.initial["next_review"]["at"]

    def test_quiet_restart_exact_expiry_and_stale_writer(self):
        self.watch.check(self.station, self.at, choose(self.initial))
        with closing(LocalWatch(self.path)) as second:
            quiet = second.check(self.station, self.due-1)
            self.assertEqual((quiet["since"], quiet["version"], quiet["checked"], quiet["changed"]),
                             (self.at, self.initial["version"], True, False))
            self.assertEqual(quiet["drafts"], self.initial["drafts"])
            # A stale write can be the first call at the expiry instant.
            with self.assertRaisesRegex(ValueError, "Evidence changed"):
                second.check(self.station, self.due, choose(quiet))
            with self.assertRaisesRegex(ValueError, "rewind"):
                self.watch.check(self.station, self.due-1, choose(quiet))
            expiry = self.watch.check(self.station, self.due)
            self.assertFalse(expiry["checked"])
            self.assertEqual((expiry["since"], expiry["status"]), (self.due, "unknown"))
            self.assertNotEqual(expiry["version"], quiet["version"])
            self.watch.check(self.station, self.due, choose(expiry))
            with self.assertRaisesRegex(ValueError, "Evidence changed"):
                second.check(self.station, self.due, choose(quiet, False))
            self.assertTrue(second.check(self.station, self.due)["checked"])
            self.assertFalse(second.check(self.station, self.due, choose(expiry, False))["checked"])

    def test_same_status_and_draft_actions_are_insufficient(self):
        expired = self.watch.check(self.station, self.due)
        self.watch.check(self.station, self.due, choose(expired))
        change = min(r["modified"] for r in audit.records(self.station) if r["modified"] > self.due)
        first = self.watch.check(self.station, change)
        self.assertEqual(expired["status"], first["status"])
        self.assertEqual(audit.compact(expired)["lines"], audit.compact(first)["lines"])
        self.assertTrue(first["changed"])
        self.assertFalse(first["checked"])
        self.assertEqual([n["id"] for n in first["notices"] if "shuttle" in n["text"].lower()], ["695483"])
        self.assertFalse(self.watch.check(self.station, change+13)["changed"])
        later = self.watch.check(self.station, change+14)
        self.assertEqual(later["status"], "updated")
        self.assertNotEqual(first["version"], later["version"])

    def test_reverting_draft_does_not_restore_an_earlier_mark(self):
        self.watch.check(self.station, self.at, choose(self.initial))
        changed = [dict(d, text=d["text"]+" amended") if d["id"] == "m01" else d for d in desk.DRAFTS]
        with patch.object(desk, "DRAFTS", changed):
            intermediate = self.watch.check(self.station, self.at)
            self.assertTrue(intermediate["changed"])
            self.assertFalse(intermediate["checked"])
        restored = self.watch.check(self.station, self.at)
        self.assertEqual(restored["drafts"], self.initial["drafts"])
        self.assertNotEqual(restored["version"], self.initial["version"])
        with self.assertRaisesRegex(ValueError, "Evidence changed"):
            self.watch.check(self.station, self.at, choose(self.initial))

    def test_independent_stations_and_legacy_marks(self):
        original = desk.Desk(self.path)
        with patch.dict("os.environ", {"DETOUR_PINECONE": ""}):
            saved = original.run(self.station, 1)
            original.run(self.station, 1, decision=choose(saved))
            self.assertFalse(self.watch.check(self.station, self.at)["checked"])
            with self.assertRaisesRegex(ValueError, "Evidence changed"):
                self.watch.check(self.station, self.at, choose(saved))
            self.assertTrue(original.run(self.station, 1)["checked"])
        other = engine.CASES["assembly"]["times"][1]
        with self.assertRaisesRegex(ValueError, "Evidence changed"):
            self.watch.check("assembly", other, choose(self.initial))
        self.assertFalse(self.watch.check("assembly", other)["checked"])

    def test_bad_arguments_do_not_commit_partial_work(self):
        before = list(self.watch.db.iterdump())
        first, *_, last = engine.CASES[self.station]["times"]
        for t in (first-1, last+1, False, "now", None, self.at+0.0):
            with self.subTest(t=t), self.assertRaises(ValueError):
                self.watch.check(self.station, t)
        for choice in ("yes", {}, {"version": None, "checked": False}, choose(self.initial, 1),
                       dict(choose(self.initial), extra="no")):
            with self.assertRaises(ValueError):
                self.watch.check(self.station, self.at, choice)
        self.assertEqual(before, list(self.watch.db.iterdump()))

    def test_only_review_metadata_persisted(self):
        for t in range(self.at+1, self.at+20):
            self.watch.check(self.station, t)
        self.assertEqual(self.watch.db.execute("SELECT COUNT(*) FROM watch_reviews").fetchone()[0], 1)
        persisted = "\n".join(self.watch.db.iterdump())
        for row in self.initial["drafts"] + self.initial["notices"]:
            self.assertNotIn(row["text"], persisted)

    def test_agrees_with_desk_without_ranking_at_all_checkpoints(self):
        other = desk.Desk(self.path)
        with closing(LocalWatch()) as w, patch.dict("os.environ", {"DETOUR_PINECONE": ""}):
            for station, case in engine.CASES.items():
                for step, t in enumerate(case["times"]):
                    state = w.check(station, t)
                    reference = other.run(station, step)
                    for key in state.keys() - {"since", "changed", "version"}:
                        self.assertEqual(state[key], reference[key], (station, step, key))


class RehearsalTests(TestCase):
    def test_reproduce_and_detect_drift(self):
        rows = audit.run()
        self.assertEqual(audit.compare(rows), (16, ["wonderland", "assembly"]))
        report = audit.REPORT.read_text(encoding="utf-8")
        self.assertEqual(audit.verify(rows, report), dict(stations=5, windows=23, checks=4269,
                         quiet=4246, rejected=18, clock=7, same=6, delay=14))
        for value in ("4,246", "14 of 60", "10:13:55", "18 stale saves", "16 of 18 transitions"):
            with self.assertRaises(ValueError):
                audit.verify(rows, report.replace(value, "changed"))
        slow = audit.run(interval=1800)
        self.assertEqual([s["events"] for s in rows], [s["events"] for s in slow])
        self.assertLess(audit.totals(slow)["quiet"], audit.totals(rows)["quiet"])

    def test_practice_restarts_and_does_not_force_a_decision(self):
        for answer, expected in (("y", "reviewed"), ("", "needs review")):
            out = []
            audit.practice(ask=lambda prompt: answer, write=out.append)
            log = "\n".join(out)
            self.assertIn("07:02:23 | loop | "+expected, log)
            self.assertIn("07:02:24 | unknown | needs review", log)
            self.assertIn("10:13:55 | unknown | needs review", log)
            self.assertIn("10:14:09 | updated | needs review", log)
            self.assertEqual(log.count("earlier version rejected"), 3)
        quit_early = []
        audit.practice(ask=lambda prompt: "q", write=quit_early.append)
        self.assertNotIn("07:02:23", "\n".join(quit_early))

    def test_tied_publication_beats_old_expiry_and_ignores_obsolete_deadline(self):
        a = dict(id="a", modified=0, start=1, end=20, closed=None)
        b = dict(a, modified=10, end=30)
        c = dict(a, modified=30, start=35, end=40)
        self.assertEqual(audit.boundaries([c, a, b], 2, 45), [2, 10, 30, 35, 40])
        self.assertEqual(audit.coverage([0, 60, 74], 120, 60), (2, 3))
        self.assertEqual(audit.coverage([0, 60, 120], 120, 60), (3, 3))
