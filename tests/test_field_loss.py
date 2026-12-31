from unittest import TestCase

from tools import code_spans as spans, copy_review as copy, copy_sources as source
from tools import field_loss as loss, update_audit as original


class FeedChecks(TestCase):
    def test_locked_selection(self):
        manifest = original.checked(source.INDEX, copy.FEEDS)
        self.assertEqual(source.totals(manifest), dict(readable=19, failures=3, empty=3, entities=73036,
                         alerts=716, distinct=794, repeated=1, selected=52, variants=70))
        manifest[0]["selected"] += 1
        with self.assertRaises(ValueError):
            source.totals(manifest)

    def test_repeated_ids_do_not_hide_an_alert_or_translation(self):
        entries = [(0, "a", "", ["Service"]), (2, "a", "", ["Service", "Hissi"]),
                   (3, "b", "ACCESSIBILITY_ISSUE", ["Works"]), (7, "c", "", ["Výtah"])]
        stats, rows = source.candidates(entries)
        self.assertEqual(stats, dict(alerts=4, repeated=1, distinct=4, selected=3, variants=4))
        self.assertEqual(rows, [(2, ["Service", "Hissi"]), (3, ["Works"]), (7, ["Výtah"])])

    def test_locked_references_and_supplementary_results(self):
        labels = original.checked(source.LABELS, copy.REFERENCES)
        results = original.checked(source.READINGS, copy.CHECKSUM)
        totals = copy.counts(labels, results)
        self.assertEqual(totals["facilities", "passenger", "current"],
                         dict(passages=5, correct=1, missed=1, extra=0, lost=0))
        self.assertEqual(totals["facilities", "affected", "before"]["correct"], 1)
        self.assertEqual(totals["facilities", "affected", "current"]["correct"], 2)
        self.assertEqual(totals["operator-outage", "passenger", "current"]["extra"], 1)
        self.assertEqual(totals["operator-outage", "affected", "current"]["missed"], 3)
        self.assertEqual(totals["facilities", "desk", "closure"]["exact_warning"], 1)
        self.assertEqual(totals["operator-outage", "desk", "closure"]["exact_warning"], 0)
        self.assertEqual(results["sep-17"]["readings"]["current"]["passenger"], ["86"])
        self.assertEqual(results["norr"]["readings"]["current"]["affected"], ["H6B"])
        self.assertEqual(results["cedarvale"]["readings"]["current"]["passenger"], ["06"])
        results["forest"]["drafts"].clear()
        with self.assertRaises(ValueError):
            copy.counts(labels, results)

    def test_unavailable_is_distinct_from_a_warning_or_a_hold(self):
        labels = original.checked(source.LABELS, copy.REFERENCES)
        results = original.checked(source.READINGS, copy.CHECKSUM)
        results["sep-6"]["drafts"]["87"] = {"unavailable": True, "direction_hold": True}
        row = copy.counts(labels, results)["facilities", "desk", "closure"]
        self.assertEqual((row["unavailable"], row["direction_hold"], row["exact_warning"],
                          row["general_hold"]), (1, 1, 0, 2))


class FieldLossChecks(TestCase):
    def test_exact_field_boundaries_and_partial_ids(self):
        self.assertEqual(loss.variants("A", "B\n C"), dict(same_line="A B\n C", heading="A", body="B\n C"))
        self.assertEqual(loss.absent("Lift 312 and 04", ["12", "4", "04"]), ["12", "4"])
        with self.assertRaises(ValueError):
            loss.variants(" ", "C")

    def test_paired_results_and_first_per_alert(self):
        rows = loss.saved_rows()
        self.assertEqual(loss.facts(), dict(copy_revisions=110, full_warnings=100, body_warnings=4,
                                          lost_warnings=96, retained_links=51))
        first = original.first(rows, "id")
        self.assertEqual(len(first), 88)
        for group, links, warnings, body, lost in [(rows, 51, 100, 4, 96), (first, 39, 87, 3, 84)]:
            full = loss.counts(group, "original", "current")
            partial = loss.counts(group, "body", "current")
            self.assertEqual(full, loss.counts(group, "same_line", "current"))
            self.assertEqual(full["desk"]["blocked"], warnings)
            self.assertEqual(partial["desk"]["blocked"], body)
            self.assertEqual(partial["desk"]["lost"], lost)
            self.assertEqual(partial["passenger"]["correct"], links)
            self.assertEqual(partial["affected"]["number_gone"], lost - 1)
            self.assertEqual(loss.counts(group, "heading", "current")["passenger"]["lost"], links)
        self.assertEqual(sum(r["original"]["drafts"] != r["body"]["drafts"] for _, r in rows), 96)

    def test_one_id_in_both_roles_counts_as_one_draft(self):
        ref, result = next((r, x) for r, x in loss.saved_rows() if r["id"] == 533160 and r["modified"] == 1698780226)
        self.assertEqual(ref["affected"], ref["expected"])
        self.assertEqual(result["original"]["current"]["conflicts"], ["858"])
        self.assertEqual(result["original"]["drafts"], {"858": "blocked"})
        self.assertEqual(result["body"]["drafts"], {"858": "held"})
        self.assertEqual(result["body"]["current"]["passenger"], ["858"])
        self.assertEqual(result["body"]["current"]["conflicts"], [])

    def test_gains_never_cancel_lost_links(self):
        full = dict(current=dict(passenger=["3"], affected=["4"]),
                    drafts={"3": "held", "4": "blocked", "5": "held", "6": "held"})
        trial = dict(current=dict(passenger=["4", "6"], affected=["5"]),
                     drafts={"3": "held", "4": "held", "5": "blocked", "6": "held"}, absent=["3"])
        ref = dict(affected=["4", "5"], expected=["3", "6"])
        counts = loss.counts([(ref, {"original": full, "trial": trial})], "trial", "current")
        self.assertEqual([counts["passenger"][k] for k in ("lost", "gained", "number_gone",
                          "new_closed_as_passenger")], [1, 1, 1, 1])
        self.assertEqual([counts["desk"][k] for k in ("lost", "new")], [1, 1])

    def test_missing_fields_or_displaced_references_fail(self):
        labels = original.checked(original.LABELS, original.LOCK)
        full = original.checked(original.RESULTS, original.RESULT_LOCK)
        for move in (lambda r: r.pop("heading"), lambda r: r["body"].update(digest="wrong"),
                     lambda r: r["body"].update(length=1500), lambda r: r["body"].update(absent=["missing"])):
            results = original.checked(loss.RESULT, loss.CHECKSUM)
            move(results[0])
            with self.assertRaises(ValueError):
                loss.validate(labels, full, results)


class EvidenceSpanChecks(TestCase):
    def test_edges_and_exact_occurrence(self):
        for text, span in [("06-ELV-B", [0, 2]), ("ELV02-B", [0, 5]), ("AB2", [2, 3]),
                           ("a1–17", [3, 5]), ("22‑D", (3, 4)), ("22. 22-B", [4, 6])]:
            self.assertEqual(spans.status(text, span), "touching", text)
        self.assertEqual(spans.status("22. 22-B", [0, 2]), "clear")
        self.assertEqual(spans.status("06-ELV-B", [0, 8]), "clear")
        self.assertEqual(spans.status("Lift 4 - west", (5, 6)), "clear")
        for span in (None, [-1, 2], [0, 8], [0, 0], ["1", 2], [True, 2], [2, 3]):
            self.assertEqual(spans.status("12 x", span), "missing")

    def test_coverage_includes_every_prediction(self):
        groups = spans.groups()
        data = original.checked(spans.RESULT, spans.CHECKSUM)
        self.assertEqual(spans.summary(groups, data), {
            "panel": dict(passages=211, correct_clear=137),
            "revisions": dict(passages=110, correct_clear=51),
            "supplement": dict(passages=8, correct_clear=1, extra_touching=1),
            "controls": dict(passages=69)})
        data["supplement"].popitem()
        with self.assertRaises(ValueError):
            spans.summary(groups, data)
