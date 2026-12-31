"""Offline checks for review prompts, answer-key separation and fixed FAQ counts."""
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from citation_watch import ReviewBook
from tools import citation_desk as desk, citation_run, evidence_audit as audit, faq_probe as faq, shift_audit


class EvidenceWorkflow(TestCase):
    def setUp(self):
        data, saved = citation_run.inputs()
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.book = ReviewBook(Path(temp.name)/"test.sqlite", data["pools"], data["questions"], "recorded")
        self.addCleanup(self.book.close)
        self.lookup = lambda q, *_: saved[q["id"]]

    def test_operator_prompt_defers_and_keeps_source_visible(self):
        log = []
        replies = iter(["*", "pier04", "yes"])
        desk.choices(self.book, "pierQ05", self.lookup, lambda _: next(replies), log.append)
        self.assertIn("size or clearance", " ".join(log))
        self.assertTrue(any(line.startswith("pier04  ") for line in log))
        self.assertEqual(self.book.view("pierQ05")["state"], "open")
        self.assertIn("Deferred. No citation changed.", log)
        replies = iter(["pier04", "VERIFIED"])
        desk.choices(self.book, "pierQ05", None, lambda _: next(replies), log.append)
        self.assertEqual(self.book.view("pierQ05")["cited"], ["pier04"])

    def test_withdrawal_during_confirmation_wins(self):
        def read(prompt):
            if "VERIFIED" in prompt:
                self.book.event("retire", "pier04", 0, False)
                return "VERIFIED"
            return "pier04"
        with self.assertRaisesRegex(ValueError, "Stale review"):
            desk.choices(self.book, "pierQ05", self.lookup, read, lambda _: None)
        self.assertEqual(self.book.view("pierQ05")["cited"], [])

    def test_missing_cue_after_withdrawal_then_human_review_after_restoration(self):
        src = {"x": "The cabin has a window.", "y": "Door width 78 cm."}
        log = []
        q = "How wide is the door?"
        self.assertEqual(desk.explain(q, src, ["x"], log.append).action, "expand")
        self.assertIn("y  Door width 78 cm.", log)
        self.assertEqual(desk.explain(q, {"x":src["x"]}, ["x"], log.append).action, "ask")
        self.assertEqual(desk.explain(q, src, ["y"], log.append).action, "review")
        self.assertIn("Verify", log[-1])

    def test_no_detail_is_not_approval_on_a_search_failure(self):
        log = []
        def outage(*_):
            raise ValueError("provider unavailable")
        desk.choices(self.book, "pierQ01", outage, lambda _: "", log.append)
        self.assertIn("Search unavailable", " ".join(log))
        self.assertIn("No automated check applies", " ".join(log))
        self.assertEqual(self.book.view("pierQ01")["state"], "open")

    def test_all_sixty_predictions_precede_grading(self):
        with patch.object(shift_audit, "locked", side_effect=AssertionError("read key")):
            predictions = audit.shift()
        _, labels = shift_audit.locked()
        counts = audit.measure(predictions, labels)
        self.assertEqual((counts["flagged"], counts["unsupported"], counts["false_alarm"]), (18, 20, []))
        self.assertEqual(counts["unflagged"], ["N10", "N26"])
        self.assertEqual(counts["recovered"], ["N01", "N04"])
        self.assertEqual((counts["before"], counts["after"], counts["extra"]), (38, 40, 3))
        self.assertEqual(predictions["N59"]["missing"], ["size or clearance"])
        self.assertFalse(predictions["N26"]["checked"])
        with self.assertRaises(ValueError):
            audit.measure(predictions, {"N59": []})

    def test_station_edition_is_local_and_ignores_labels(self):
        from contextlib import redirect_stdout
        with TemporaryDirectory() as td, patch.object(desk.gateway, "_request", side_effect=AssertionError), \
                patch.object(shift_audit, "locked", side_effect=AssertionError):
            output = StringIO()
            args = ["desk", "--shift", "maverick", "--book", str(Path(td)/"test.sqlite")]
            original = desk.session
            with patch.object(desk.sys, "argv", args), patch.object(desk, "session") as session:
                def run(book, lookup):
                    commands = iter(["N59", "m03", "", "N26", "", "quit"])
                    original(book, lookup, lambda _: next(commands), output.write)
                session.side_effect = run
                with redirect_stdout(output):
                    desk.main()
            self.assertIn("size or clearance", output.getvalue())
            self.assertIn("No automated check applies", output.getvalue())
            self.assertNotIn("N01 [", output.getvalue())

    def test_faq_record_and_group_boundaries(self):
        receipt = audit.faq_receipt()
        with patch("builtins.print"):
            faq.summarize(receipt)
        primary = [r for r in receipt["rows"] if r["panel"] == "primary"]
        self.assertEqual(len(primary), 30)
        self.assertEqual([sum(bool(r[k]) for r in primary) for k in ("needs", "original", "adjacent")], [6, 1, 2])
        bad = deepcopy(receipt)
        bad["rows"][9]["replacement"] = 11
        with self.assertRaises(ValueError), patch("builtins.print"):
            faq.summarize(bad)
        with self.assertRaisesRegex(ValueError, "text changed"):
            faq.score({"space": [("Which platform?", "1")]})

    def test_parser_ignores_rating_controls_icons_and_menu_links(self):
        rows = {
            "space": '<button aria-controls="answer-3">Fee?<span aria-hidden="true">+</span></button>'
                     '<div id="answer-3">Free.<div class="not-prose">Vote</div></div>',
            "eastbay": '<a href="#">Menu?</a><h2>Fee?</h2><div data-widget_type="text-editor.default"><p>Free.</p></div>',
            "capitol": '<div data-accordion-trigger>Topic</div><div data-accordion-body>Skip</div>'
                       '<div data-accordion-trigger>Fee?<svg><title>Icon</title></svg></div>'
                       '<div data-accordion-body><div>Free.</div></div>',
        }
        for source, html in rows.items():
            self.assertEqual(faq.extract(source, (html*10).encode()), [("Fee?", "Free.")]*10)
