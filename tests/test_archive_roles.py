"""A change in how a description is presented cannot mask other changes."""
import hashlib
import unittest

from tools.status_audit import check_relabel


class ArchiveRoleTests(unittest.TestCase):
    def test_move_entire_span_once_or_fail(self):
        text = "Move boxes."
        before = dict(description_spans=[[0, 10], [0, 4]], model=["08"])
        entry = dict(span=[0, 10], kind="goods", ids=[])
        current = dict(purpose_limits=[entry])
        expected = hashlib.sha256(text.encode()).hexdigest(), 0, 10, "goods"
        result = check_relabel(text, before, current, expected)
        self.assertEqual(dict(description_spans=[[0, 4]], model=["08"]), result)
        self.assertEqual(2, len(before["description_spans"]))
        for entries in ([], [entry, entry], [dict(entry, ids=["1"])],
                        [dict(entry, kind="staff")], [dict(entry, span=[0, 9])]):
            with self.assertRaises(ValueError):
                check_relabel(text, before, dict(purpose_limits=entries), expected)
        with self.assertRaises(ValueError):
            check_relabel(text.upper(), before, current, expected)
        with self.assertRaises(ValueError):
            check_relabel(text, result, current, expected)
