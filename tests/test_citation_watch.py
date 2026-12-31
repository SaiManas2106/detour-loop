"""Stateful citation checks with recorded or synthetic replies. No network access."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from citation_search import gateway
from citation_watch import ReviewBook
from tools import citation_audit as audit, citation_run as run


class CitationWatchTests(TestCase):
    @classmethod
    def setUpClass(cls):
        bundle, cls.hits = run.inputs()
        cls.inputs = bundle["pools"], bundle["questions"]

    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.file = Path(work.name) / "book.sqlite"
        self.book = self.start()
        self.addCleanup(self.book.close)

    def start(self):
        return ReviewBook(self.file, *self.inputs, "recorded")

    def test_bad_lookup_never_cached_and_recovery_survives_restart(self):
        key = "pierQ07"
        bad = deepcopy(self.hits[key])
        bad[1]["id"] = "forge01"
        with patch("citation_search.search", side_effect=[[], bad, gateway.GatewayError("No search"),
                                                          self.hits[key]]) as call:
            for exc in (ValueError, ValueError, gateway.GatewayError):
                with self.assertRaises(exc):
                    self.book.retrieve(key, call)
                self.assertEqual(self.book.view(key)["first_read"], [])
            self.assertEqual(self.book.retrieve(key, call)[0], "loaded")
            with self.start() as other:
                self.assertEqual(other.retrieve(key, call)[0], "reused")
            self.assertEqual(call.call_count, 4)

    def test_only_cited_sources_reopen_even_if_a_result_is_high(self):
        b, key = self.book, "pierQ01"
        for k in (key, "pierQ05"):
            b.retrieve(k, lambda q, *_: self.hits[q["id"]])
        view = b.view(key)
        for lines in ([], ["forge01"], ["pier04", "pier04"], ["unknown"]):
            with self.assertRaises(ValueError):
                b.cite(key, lines, view["token"])
        b.cite(key, ["pier04"], view["token"])
        self.assertIn("pier04", b.view("pierQ05")["first_read"])
        self.assertEqual(b.event("event", "pier04", 0, False), [key])
        self.assertEqual(b.view("pierQ05")["state"], "open")
        self.assertNotIn("pier04", b.view("pierQ05")["first_read"])
        with self.assertRaises(ValueError):
            b.cite(key, ["pier04"], b.view(key)["token"])
        self.assertEqual(b.pending(), {key: ["pier04"]})

    def test_multiple_changes_stale_tokens_and_restoration(self):
        b, key = self.book, "pierQ07"
        with self.start() as second:
            token = second.view(key)["token"]
            b.cite(key, ["pier07", "pier08"], token)
            with self.assertRaisesRegex(ValueError, "Stale"):
                second.cite(key, ["pier08"], token)
            previous = b.view(key)["token"]
            self.assertEqual(b.event("one", "pier07", 0, False), [key])
            self.assertEqual(second.event("two", "pier08", 0, False), [])
            self.assertEqual(second.pending(), {key: ["pier07", "pier08"]})
            b.event("restore", "pier08", 1, True)
            b.event("back", "pier07", 1, True)
            self.assertEqual(b.event("one", "pier07", 0, False), [])
            self.assertEqual(second.pending(), {key: []})
            with self.assertRaisesRegex(ValueError, "Stale"):
                second.cite(key, ["pier07"], previous)
            second.cite(key, ["pier08"], second.view(key)["token"])
            self.assertEqual(b.event("withdraw", "pier07", 2, False), [])
            self.assertEqual(b.pending(), {})

    def test_reject_out_of_order_cross_edition_and_reused_identity(self):
        self.book.event("closed", "pier07", 0, False)
        for event in (("bad", "pier07", 0, True), ("closed", "pier08", 0, False),
                      ("restore", "unknown", 1, True), ("repeat", "pier07", 1, False)):
            with self.assertRaises(ValueError):
                self.book.event(*event)
        changed = deepcopy(self.inputs)
        changed[0]["pier"][0]["pier07"]["text"] += " An edit."
        for inputs, mode in ((changed, "recorded"), (self.inputs, "sprite")):
            with self.assertRaises(ValueError):
                ReviewBook(self.file, *inputs, mode)
        self.assertNotIn("pier07", self.book.view("pierQ07")["available"])

    def test_choose_evidence_and_resume_without_lookup(self):
        from tools.citation_desk import session
        out = []
        commands = iter(["pierQ07", "*", "pier07 pier08", "pierR02", "pier08 pier07",
                         "pierQ01", "pier04", "pierQ05", "", "withdraw pier07", "y", "quit"])
        session(self.book, lambda q, *_: self.hits[q["id"]], lambda _: next(commands), out.append)
        self.assertIn("New checks · pierQ07, pierR02", out)
        self.assertEqual(self.book.view("pierQ05")["state"], "open")
        with self.start() as restored:
            commands = iter(["pierQ07", "pier07", "restore pier07", "y", "quit"])
            session(restored, None, lambda _: next(commands), out.append)
            self.assertIn("Cite distinct current lines at this station", out)
            self.assertEqual(restored.pending(), {"pierQ07": [], "pierR02": []})
            self.assertEqual(restored.source_version("pier07"), 2)

    def test_offline_restart_and_input_pin(self):
        with patch.dict("os.environ", {"DETOUR_PINECONE": ""}):
            with self.assertRaisesRegex(ValueError, "Private hybrid"):
                run.exercise(live=True)
        record = run.exercise()
        self.assertEqual(record["reused"], 5)
        self.assertEqual(record["stale_refused"], 2)
        self.assertEqual(record["reopened"], ["pierQ07", "pierR02"])
        self.assertEqual(record["unanswered"], ["pierQ05"])
        self.assertEqual(record["evidence"]["forgeR01"]["shown"], ["forge01", "forge02", "forge03"])
        with patch.object(run, "BUNDLE", self.file.parent / "altered.json"):
            run.BUNDLE.write_text("{}")
            with self.assertRaises(ValueError):
                run.run_step("collect", self.file, True)

    def test_scores_use_real_channel_ranks_with_all_negatives_retained(self):
        data = audit.material()
        totals, orders = audit.scores(*data)
        all_cases = totals["all"]
        self.assertEqual((len(orders), all_cases["text"]["complete"], all_cases["meaning"]["complete"],
                          all_cases["hybrid"]["complete"]), (85, 43, 51, 47))
        self.assertEqual(all_cases["ties"]["won"], ["forgeR01"])
        self.assertEqual(all_cases["ties"]["lost"], [])
        self.assertEqual(all_cases["ties"]["absent_lines"], 67)
        self.assertEqual(all_cases["matched"]["lines"], all_cases["ties"]["lines"])
        for method in ("local", "text", "meaning", "hybrid"):
            self.assertEqual((all_cases[method]["lines"], all_cases[method]["absent_lines"]), (170, 66))
        changed = dict.fromkeys(data[1], [])
        no_labels, same_orders = audit.scores(*data[:3], changed, data[4])
        self.assertEqual(same_orders, orders)
        self.assertEqual(no_labels["all"]["meaning"]["complete"], 0)
