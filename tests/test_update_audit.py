"""Revised-alert recount and separation from new operators."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import update_audit as u


class UpdateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.refs = u.checked(u.LABELS, u.LOCK)
        cls.readings = u.checked(u.RESULTS, u.RESULT_LOCK)
        cls.rows = u.validate(cls.refs, cls.readings)

    def test_locked_roles_and_recall(self):
        for name, group in u.subsets(self.rows).items():
            counts = u.roles(group)
            for role in counts.values():
                self.assertEqual(role["lost"], 0, name)
            links = counts["passenger"]
            self.assertEqual(links["current_missed"] + links["current_extra"], 0, name)
        all_roles = u.roles(self.rows)
        self.assertEqual(all_roles["passenger"]["current_correct"], 51)
        self.assertEqual(all_roles["affected"]["gained"], 3)
        self.assertEqual(all_roles["affected"]["current_missed"], 21)

    def test_overlap_removed_before_grouping(self):
        groups = list(u.subsets(self.rows).values())
        self.assertEqual(list(map(len, groups)), [110, 88, 109, 71])
        rows = groups[-1]
        self.assertFalse(any(ref["flags"] for ref, out in rows))
        for key in ("pattern", "id"):
            self.assertEqual(len({ref[key] for ref, out in rows}), len(rows))
        self.assertEqual(u.roles(rows)["passenger"]["current_correct"], 25)
        self.assertEqual(sum(bool(ref["expected"]) for ref, out in rows), 18)

    def test_contradiction_counts_twice_for_extraction_once_for_drafts(self):
        self.assertEqual(u.conflicts(self.rows), (1, 0, 0))
        counts, misses = u.diagnostic(self.rows)
        self.assertEqual(counts["both"], {"blocked": 1})
        self.assertEqual(counts["closed only"], {"held": 21, "blocked": 99})
        self.assertEqual(counts["passenger only"], {"held": 50})
        self.assertEqual(misses[338973], 19)
        self.assertEqual(sum(misses.values()), 21)

    def test_reject_partial_or_invalid_comparisons(self):
        for edit in ("missing", "unknown", "limit", "spurious"):
            out = deepcopy(self.readings[0])
            code = next(iter(out["drafts"]))
            if edit == "missing":
                del out["drafts"][code]
            elif edit == "unknown":
                out["drafts"][code] = "approved"
            elif edit == "limit":
                out["drafts"][code] = "over_limit"
            else:
                out["current"]["conflicts"] = [code]
            with self.assertRaises(ValueError, msg=edit):
                u.validate(self.refs[:1], [out])

    def test_limit_is_not_an_automatic_hold(self):
        self.assertEqual(u.compare("a" * 1601, "101"), "over_limit")
        self.assertEqual([x["drafts"] for x in self.readings if x["length"] > 1600], [{}])

    def test_reject_reorder_duplicate_or_changed_input(self):
        with self.assertRaises(ValueError):
            u.validate(self.refs, self.readings[::-1])
        with self.assertRaises(ValueError):
            u.validate(self.refs[:1] * 2, self.readings[:1] * 2)
        ref = self.refs[0]
        with TemporaryDirectory() as folder:
            path = Path(folder)
            bad = [ref["id"], ref["modified"], "123", "Changed heading", "Different body"]
            (path / u.selection.FILE).write_text(json.dumps([bad]), encoding="utf-8")
            with self.assertRaises(ValueError):
                u.inputs([ref], path)

    def test_revision_continuity_is_separate_from_release_comparison(self):
        passengers, lost = u.continuity(self.rows, "expected")
        self.assertEqual((passengers["pairs"], passengers["retained"], lost), (22, 9, []))
        self.assertEqual(passengers["added"], 3)
        closed, lost = u.continuity(self.rows, "affected")
        self.assertEqual((closed["retained"], closed["missed_both"], closed["lost"]), (13, 16, 1))
        self.assertEqual(lost, [(684720, 1765946917, 1765947268, "983")])
        self.assertEqual(u.roles(self.rows)["affected"]["lost"], 0)

    def test_update_order_must_be_unambiguous_within_an_alert(self):
        with self.assertRaises(ValueError):
            u.continuity(self.rows[::-1], "expected")
        with self.assertRaises(ValueError):
            u.continuity(self.rows[:1] * 2, "affected")

    def test_alert_revisions_cannot_inflate_primary_score(self):
        primary = u.nv.checks(u.nv.entries())["all eligible"]
        self.assertFalse({x.digest for x in primary} & {r["digest"] for r in self.refs})
        self.assertFalse(any(x.operator == "mbta" for x in primary))
