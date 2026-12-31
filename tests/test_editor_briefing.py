from copy import deepcopy
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from tools import directory_screen as directory, editor_briefing as briefing, language_queue as queue
from tools import notice_languages as readings


class DirectoryTests(TestCase):
    def test_complete_recount_has_no_observations_on_failed_requests(self):
        rows = directory.saved()
        self.assertEqual(len(rows), 223)
        self.assertEqual(directory.totals(rows), dict(downloaded=198, readable=196, empty=69,
                         feeds_with_matches=13, selected=64, variants=318, entities=8489,
                         alerts=4333, repeated=0, distinct=3463, blank=8))
        for bad in (rows[:-1], [rows[0], *rows[0:-1]], [*rows, {"id": "mdb-2424"}]):
            with self.assertRaises(ValueError):
                directory.totals(bad)
        next(r for r in rows if r["status"] != "download")["alerts"] = 0
        with self.assertRaises(ValueError):
            directory.totals(rows)

    def test_discovery_includes_japanese_and_earlier_terms(self):
        for phrase in ("ＥＶ", "エレベータ", "felvonó", "лифт", "Ascenseur", "hissen", "elevator"):
            self.assertTrue(directory.selected(phrase), phrase)
        self.assertFalse(directory.selected("Bus 18 moved to stop 44"))

    def test_first_readings_are_paired_and_no_control_changes_the_operator_score(self):
        packet = readings.saved()
        all_views = readings.groups(packet)
        for group, counts in [("en", (10, 0, 0)), ("other", (10, 1, 25)), ("all", (20, 1, 25))]:
            stats = all_views[group]["passenger"]
            for version in ("before", "current"):
                self.assertEqual(tuple(stats[version + "_" + k] for k in ("correct", "extra", "missed")), counts)
            self.assertEqual(stats["lost"], 0)
        self.assertEqual(all_views["all"]["affected"]["gained"], 4)
        self.assertEqual(all_views["all"]["affected"]["lost"], 0)
        for bad in [packet[:-1], packet[::-1], [*packet, packet[-1]]]:
            with self.assertRaises(ValueError):
                readings.groups(bad)
            with self.assertRaises(ValueError):
                queue.reconstruct(bad)


def view(lang, passenger=(), affected=(), heading=True):
    return dict(lang=lang, passenger=list(passenger), affected=list(affected), heading=heading, body=True)


class LanguageQueueTests(TestCase):
    def test_alert_boundaries_do_not_create_cross_event_conflicts(self):
        a = view("en", ["02"], ["1"])
        b = view("es", ["1"], ["2"])
        self.assertEqual(queue.event("alpha", [a])["conflicts"], [])
        self.assertEqual(queue.event("beta", [b])["conflicts"], [])
        self.assertEqual(queue.compare([a, b])["conflicts"], ["1"])
        self.assertEqual(queue.compare([b, a])["conflicts"], ["1"])
        self.assertEqual(queue.compare([view("fr", ["10"], ["10"])])["conflicts"], ["10"])

    def test_agreement_does_not_detect_shared_misses(self):
        self.assertEqual(queue.compare([view("en"), view("fr")])["reasons"], [])
        self.assertEqual(queue.compare([view("en"), view("fr", heading=False)])["missing"], ["fr"])
        with self.assertRaises(ValueError):
            queue.compare([view("en"), view("EN")])
        with self.assertRaises(ValueError):
            queue.translations(SimpleNamespace(translation=[SimpleNamespace(language="en", text=" ")]))

    def test_guard_does_not_use_reference_labels_to_choose_alerts(self):
        packet = readings.saved()
        rows = queue.reconstruct(packet)
        other = readings.labels()
        for event in other:
            event.update(affected=["test"], expected=["unseen"])
            for v in event["views"]:
                v["printed"] = []
        with patch.object(readings, "labels", return_value=other):
            self.assertEqual(queue.reconstruct(packet), rows)
        counts = queue.audit(rows)
        self.assertEqual(counts, dict(events=14, flagged=8, conflicts=1, missing_events=3,
                         missing_titles=21, views=77, absent_number=14, closure_errors=46, closure_flagged=38,
                         alternative_errors=15, alternative_flagged=15))
        self.assertEqual([r["alert"] for r in rows if r["conflicts"] == ["901"]], ["1053542"])
        rows[-1]["reasons"] = []
        with self.assertRaises(ValueError):
            queue.audit(rows)


class BriefingTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = briefing.build()

    def test_complete_question_counts_and_sensitivity(self):
        s = self.data["search"]
        self.assertEqual(s["overall"], dict(questions=85, supported=52, absent=33, both=42, neither=4,
                         only_pine=5, only_word=1, pine=47, word=43, delta=4))
        self.assertEqual((s["totals"]["test"]["delta"], s["totals"]["follow"]["delta"]), (3, 1))
        self.assertEqual(len(s["omit"]), 9)
        self.assertEqual({s["omit"][x]["delta"] for x in ("orchard", "forge")}, {2, 5})
        for name, result in s["omit"].items():
            subset = [r for r in s["rows"] if r["station"] != name]
            self.assertEqual(briefing.tally(subset), result)
            self.assertGreater(result["delta"], 0)

    def test_pair_never_counts_a_partial_or_absent_answer_as_complete(self):
        item = dict(station="sample", id="q", expected=["a", "c"], order=dict(
            pine=["a", "b"], word=["a", "c"], source=["a", "b", "c"]))
        self.assertEqual(briefing.paired(item)["result"], "word")
        item["expected"] = []
        self.assertEqual(briefing.paired(item)["result"], "absent")
        item["order"]["word"] = ["a", "a"]
        with self.assertRaises(ValueError):
            briefing.paired(item)

    def test_paired_results_must_match_public_exercise(self):
        data = briefing.staged_review.build()
        public = [dict(split=k, id=q["id"], station=q["station"], query=q["question"], expected=q["expected"],
                       bm25=q["order"]["word"][:2], docs=[{"id": d, "text": data["docs"][d]} for d in q["order"]["pine"]])
                  for k, group in data["sets"].items() for q in group]
        self.assertEqual(self.data["search"], briefing.compare(data, public))
        for field in ("bm25", "expected", "station", "query", "docs"):
            altered = deepcopy(public)
            altered[-1][field] = []
            with self.assertRaises(ValueError):
                briefing.compare(data, altered)
        with self.assertRaises(ValueError):
            briefing.compare(data, public + [public[0]])

    def test_briefing_is_local_and_no_source_or_respondent_data_is_embedded(self):
        self.assertEqual(briefing.report(self.data), briefing.REPORT.read_text(encoding="utf-8"))
        page = briefing.page(self.data)
        self.assertIn("connect-src 'none'", page)
        for marker in ("fetch(", "XMLHttpRequest", "localStorage", "sessionStorage", "sendBeacon",
                       "TR1-", "TR2-", "DL1-", "<form", "<input", "__EVIDENCE__", "script src="):
            self.assertNotIn(marker, page)
        changed = deepcopy(self.data)
        changed["search"]["examples"][0]["question"] = "</script><input>"
        self.assertNotIn("</script><input>", briefing.page(changed))
