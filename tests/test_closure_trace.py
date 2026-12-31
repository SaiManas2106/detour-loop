from collections import Counter
import json
from unittest import TestCase

from tools import closure_trace as trace


class CodeDiagnostics(TestCase):
    def test_controlled_grid_is_complete_without_role_swaps_or_partial_ids(self):
        rows = trace.contrasts()
        self.assertEqual(len({text for *_, text in trace.fabricate()}), 90)
        self.assertEqual(Counter(r[0] for r in rows), dict.fromkeys(trace.CODES, 15))
        self.assertEqual(rows, json.loads(trace.REPORT.read_bytes())["grid"])
        for code, layout, cue, candidates, affected, suggested in rows:
            simple = code in ("47", "BX47", "EK653")
            direct = layout == "english" or (layout == "0" and cue != "HS")
            self.assertEqual(affected, [code] if simple and direct else [])
            self.assertEqual(suggested, [code] if simple and layout == "use" else [])
            self.assertEqual(code in candidates, bool(affected or suggested))

    def test_post_hoc_hs_guard_and_cue_have_separate_effects(self):
        # The token match survives. A second check rejects it before role assignment.
        for suffix, roles in [("HS", []), ("hs", ["other"]), (": HS", ["other"]),
                              ("hors service", ["closure"])]:
            text = "Ascenseur 47 " + suffix + "."
            with self.subTest(text=text):
                self.assertEqual(trace.rel.AFTER.search(text)["group"], "47")
                result = trace.mention_trace(text, "47")
                self.assertEqual(result["relation"], roles)
                self.assertEqual(result["heading_cue"], roles == ["closure"])

    def test_ambiguous_occurrence_refused(self):
        for text in ("Ascenseur indisponible.", "Ascenseur 47 et ascenseur 47."):
            with self.assertRaises(ValueError):
                trace.mention_trace(text, "47")

    def test_source_shift_and_actual_editor_decisions(self):
        saved = json.loads(trace.REPORT.read_bytes())["sources"]
        self.assertEqual(len(saved), 4)
        self.assertEqual(sum("drafts" in row for row in saved.values()), 3)
        for ref in trace.rouen.locked():
            row = saved[ref["id"]]
            if not ref["affected"]:
                self.assertNotIn("drafts", row)
                continue
            code, = ref["affected"]
            self.assertEqual(row["shape"], code == "EK653")
            self.assertTrue(row["in_heading"] and row["body_cue"])
            self.assertFalse(any(row[k] for k in ("survives", "heading_cue", "group", "relation", "document")))
            self.assertEqual([(r[0], r[1]) for r in row["drafts"]],
                             [(c, lang) for c in (code, "82") for lang in ("fr", "en")])
            for proposed, _, found, blocked, hold, status in row["drafts"]:
                self.assertEqual(found, [proposed] if proposed in ("EK653", "82") else [])
                self.assertEqual((blocked, hold, status), ([], True, "manual"))


class PanelTests(TestCase):
    def test_unlabeled_is_distinct_from_empty_and_losses_cannot_cancel_gains(self):
        def row(key, gold, before, current):
            return trace.nv.Entry(key, "A", "A", "A", [((), role) for role in (gold, before, current)])
        rows = [row("unknown", None, [], ["1"]), row("empty", [], [], ["1"]),
                row("paired", ["1", "2", "3"], ["1"], ["2"])]
        counts = trace.breakdown(rows, {"empty": [], "paired": ["2", "3"]})
        self.assertEqual(counts, dict(unlabeled=1, labeled=2, positives=1, expected=3, correct=1,
                                      extra=1, lost=1, gained=1, outside=0,
                                      with_candidate=1, without_candidate=1))

    def test_all_closure_references_including_empty_labels(self):
        rows = trace.panel()
        results = json.loads(trace.REPORT.read_bytes())
        probes = trace.validate(results, rows)
        self.assertEqual(trace.breakdown(rows, probes),
                         dict(unlabeled=151, labeled=60, positives=30, expected=38, correct=7,
                              extra=0, lost=0, gained=4, outside=0, with_candidate=3, without_candidate=28))
        results["candidates"].popitem()
        with self.assertRaises(ValueError):
            trace.validate(results, rows)
