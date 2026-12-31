"""Live claims must match evidence. These tests never access external services."""
from collections import Counter
import json
from unittest import TestCase

from tools import change_audit, entry_check as gate, reader_coverage
import revision_check


class ReleaseTests(TestCase):
    def test_published_claims_match_actual_evidence(self):
        # Build in memory, so clean checkouts do not need artifacts or network access.
        from tools import showcase
        html = showcase.build()
        trace = json.loads((gate.ROOT / "data/sprite-trace.json").read_bytes())
        panel = gate.change_audit.nv.entries()
        counts = gate.evidence(html, trace, panel)
        self.assertEqual((counts["pairs"], counts["rest"], counts["pair_clicks"], counts["rest_clicks"]),
                         (512, 550, 171, 38))
        self.assertEqual((counts["panel"], counts["eligible"], counts["operators"]), (205, 12, 6))
        self.assertEqual(gate.guide(counts), gate.GUIDE.read_text(encoding="utf-8"))
        review = (gate.ROOT / "docs/competition-review.md").read_text(encoding="utf-8")
        gate.check_review(counts, review)
        for key in ("clear", "previous_extra", "extra"):
            with self.assertRaises(ValueError):
                gate.check_review({**counts, key: 8}, review)
        readme, operators, volunteer = [(gate.ROOT / p).read_text(encoding="utf-8") for p in
                                       ("README.md", "docs/operator-panel.md", "docs/volunteer.md")]
        gate.verify_copy(counts, readme, operators, volunteer)
        for key in ("first", "passages", "panel", "exercises", "busan", "hourly", "hits", "earlier",
                    "copy_revisions", "retained_links", "full_warnings", "body_warnings",
                    "board_rows", "board_changed", "board_stopped", "shift_flagged", "shift_notes", "shift_routes"):
            with self.assertRaises(ValueError, msg=key):
                gate.verify_copy({**counts, key: "9999"}, readme, operators, volunteer)
        with self.assertRaises(ValueError):
            gate.evidence(html, trace[:-1], panel)
        with self.assertRaises(ValueError):
            gate.check_draft("Demo pending")

    def test_known_reading_gap_with_different_digit_lengths(self):
        # Post-hoc diagnostic for the frozen release. Never count as field accuracy.
        for first, second in (("07","12"), ("263","948"), ("5111","3524")):
            passage = f"Use elevators {first} (north platform) or {second} (south platform)."
            forms = [passage, passage.replace(" (north platform)", ""),
                     passage.replace("or ", "or elevator ")]
            for version, expected in zip(forms, [{first}, {first,second}, {first,second}], strict=True):
                self.assertEqual(reader_coverage.candidates(version), expected)
                self.assertEqual(set(revision_check.extract(version)["passenger"]), expected)
            self.assertTrue(revision_check.wording_changes(passage, "Use the shuttle.")["prior"])

    def test_one_family_accounts_for_all_missed_recommendations(self):
        rows = change_audit.saved()
        missing = Counter(ref["pattern"] for ref, out in rows
                          if set(ref["expected"]) - set(out["current"]["passenger"]))
        self.assertEqual(list(missing.values()), [3])
        self.assertNotIn("changes-raw57", gate.GUIDE.read_text(encoding="utf-8"))
