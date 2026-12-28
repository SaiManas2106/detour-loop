"""Synthetic inputs only. No volunteer responses."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import volunteer


class VolunteerTest(unittest.TestCase):
    def setUp(self):
        private = TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.path = Path(private.name) / "private-filename.txt"

    def test_choice_order_bitmasks_and_unsure(self):
        self.assertEqual(volunteer.decode("DL1-317373-1"), (
            ("994", "995"), ("965",), ("1", "748", "749"), ("2", "782"),
            ("744", "745", "800"), ("52", "128")))
        self.assertEqual(volunteer.decode("DL1-012342-2"), (
            (), ("965",), ("748",), ("2", "782"), ("800",), ("128",)))
        self.assertEqual(volunteer.decode("DL1-??????-9"), (None,) * 6)

    def test_bad_codes_including_correct_checksum_for_unavailable_choices(self):
        for code in ("DL1-400000-4", "DL1-020000-4", "DL1-000400-6", "DL1-000004-4",
                     "DL1-000000-1", "DL1-??????-0", "DL2-000000-0", "DL1-00000-0",
                     "DL1-000000-０", "DL1-000000-0 name", "DL1-000000-0\n", ""):
            with self.subTest(code=code), self.assertRaises(ValueError):
                volunteer.decode(code)

    def test_repeats_warn_and_cannot_create_agreement_by_default(self):
        self.path.write_bytes(b"\xef\xbb\xbfDL1-204030-9\r\nDL1-204030-9\r\n")
        out, err = StringIO(), StringIO()
        with patch.object(volunteer, "reader_counts") as readers, redirect_stdout(out), redirect_stderr(err):
            volunteer.main([str(self.path)])
        readers.assert_not_called()
        report = json.loads(out.getvalue())
        self.assertEqual(report["participants_counted"], 1)
        self.assertEqual(report["repeated_codes"], 1)
        self.assertEqual(report["unanimous_exact"]["agreed"], 0)
        self.assertIsNone(report["readers_on_unanimous_items"])
        self.assertIn("excluded", err.getvalue())
        self.assertNotIn("DL1-204030-9", out.getvalue() + err.getvalue())
        self.assertNotIn(self.path.name, out.getvalue() + err.getvalue())
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            volunteer.main(["--count-repeats", str(self.path)])
        self.assertIn("included", err.getvalue())
        report = json.loads(out.getvalue())
        self.assertEqual(report["participants_counted"], 2)
        self.assertEqual(report["unanimous_exact"]["agreed"], 6)
        self.assertEqual(set(report["readers_on_unanimous_items"]),
                         {"previous_exact", "current_exact", "items"})

    def test_only_all_definite_exact_matches_reach_both_readers(self):
        self.path.write_text("DL1-204030-9\nDL1-304?30-6\nDL1-?04030-6\n")
        with patch("tools.human_review.score", return_value={"exact": 1}) as score:
            result = volunteer.summarize(self.path)
        self.assertEqual(result["coverage"], dict(definite_answers=16, total_answers=18))
        self.assertEqual(result["unanimous_exact"],
                         dict(agreed=4, all_definite_with_two_or_more=4, total_items=6))
        self.assertEqual(result["items"][0]["counts"], {"995": 1, "994, 995": 1, "unsure": 1})
        self.assertEqual(result["items"][1]["counts"], {"none": 3})
        self.assertEqual(result["items"][3]["counts"], {"none": 2, "unsure": 1})
        self.assertEqual(score.call_count, 2)
        for call in score.call_args_list:
            cases, answers = call.args
            self.assertEqual(answers, {"481163": (), "670697": ("749",),
                                       "651832": ("744", "745"), "674614": ()})
            self.assertEqual([case["id"] for case in cases], list(answers))
            self.assertTrue(all(case["source"] == "" for case in cases))
        self.assertEqual(score.call_args_list[0].kwargs, {"prior": True})
        self.assertEqual(score.call_args_list[1].kwargs, {})

    def test_all_disagree_or_unsure(self):
        for second, eligible in (("DL1-317373-1", 6), ("DL1-??????-9", 0)):
            self.path.write_text("DL1-000000-0\n" + second)
            with patch.object(volunteer, "reader_counts") as readers:
                report = volunteer.summarize(self.path)
            readers.assert_not_called()
            self.assertEqual(report["unanimous_exact"], dict(
                agreed=0, all_definite_with_two_or_more=eligible, total_items=6))

    def test_invalid_file_rejected_without_partial_output_or_disclosure(self):
        for data in (None, b"", b"\xff", b"DL1-000000-0\n\n",
                     b"DL1-000000-0\nprivate-name DL1-000000-0"):
            if data is not None:
                self.path.write_bytes(data)
            out, err = StringIO(), StringIO()
            with redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as exc:
                volunteer.main([str(self.path)])
            self.assertEqual(exc.exception.code, 2)
            self.assertEqual(out.getvalue(), "")
            for token in ("private-name", "DL1-000000-0", self.path.name):
                self.assertNotIn(token, err.getvalue())
