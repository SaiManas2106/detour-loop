"""No live services. Revisions must not change any current prediction."""
from collections import Counter
import http.client
from itertools import product
import json
import threading
from unittest import TestCase
from unittest.mock import patch

from app import Handler, ThreadingHTTPServer
import revision_check as check
from tools import change_audit, change_demo


def copy(ts, closed=(), suggested=(), scope=("Agency", "Station", "Alert", "facility")):
    return dict(modified=ts, scope=scope, affected=list(closed), passenger=list(suggested))


class HistoryTests(TestCase):
    def test_text_diff_does_not_depend_on_recognized_ids(self):
        a = "↑ Lift 8 (east) or 012. 駅"
        b = "↑ Lift 8 (east) or 013. 駅"
        change = check.wording_changes(a, b)
        self.assertEqual([a[i:j] for i,j in change["prior"]], ["012"])
        self.assertEqual([b[i:j] for i,j in change["current"]], ["013"])
        self.assertEqual(check.wording_changes(b, b), {"prior": [], "current": []})
        self.assertEqual(check.wording_changes("Lift 8", "Lift 8, 09")["current"], [[6, 10]])

    def test_role_evidence_is_never_transferred_or_invented(self):
        # Exhaust all 4^3 possible states for one ID, with aliases and formatting changes.
        for code in ("07", "7", "R1", "04-2", "③", "昇降機A"):
            for sequence in product(range(4), repeat=3):
                frames = [copy(i, [code] if state & 1 else [], [code] if state & 2 else [])
                          for i, state in enumerate(sequence)]
                before = json.dumps(frames)
                results = check.timeline(frames)
                self.assertEqual(before, json.dumps(frames))
                self.assertEqual(results[:2], check.timeline(frames[:2]))
                for i, result in enumerate(results):
                    self.assertEqual(result["conflicts"], [code] if sequence[i] == 3 else [])
                    for role in check.ROLES:
                        self.assertEqual(result[role]["current"], frames[i][role])
                        sources = [j for j in range(i) if code in frames[j][role]]
                        expect = {code: sources[-1]} if sources and code not in frames[i][role] else {}
                        self.assertEqual(result[role]["check"], expect)

    def test_distinct_lookalikes_and_recovery(self):
        result = check.timeline([copy(0, ["07", "7"]), copy(1, ["7"]), copy(2), copy(3, ["07"])])
        self.assertEqual(result[1]["affected"]["check"], {"07": 0})
        self.assertEqual(result[2]["affected"]["check"], {"07": 0, "7": 1})
        self.assertEqual(result[3]["affected"]["check"], {"7": 1})
        self.assertEqual(result[3]["affected"]["current"], ["07"])

    def test_all_identity_boundaries_clear_prior_references(self):
        a = copy(1, ["8"], ["9"])
        for j in range(4):
            new = list(a["scope"])
            new[j] = "different"
            rows = check.timeline([a, copy(2, ["9"], ["8"], tuple(new)),
                                   copy(3, scope=tuple(new)), copy(4)])
            self.assertTrue(rows[1]["reset"])
            self.assertEqual(rows[1]["affected"]["check"], {})
            self.assertEqual(rows[2]["affected"]["check"], {"9": 1})
            self.assertEqual(rows[2]["passenger"]["check"], {"8": 1})
            self.assertTrue(rows[3]["reset"])
            self.assertFalse(any(rows[3][key]["check"] for key in check.ROLES))

    def test_no_guessing_times_or_identifiers(self):
        for bad in [copy(5), copy(4), copy(True), copy(6, [42]), copy(6, scope=("same",))]:
            with self.assertRaises(ValueError):
                check.timeline([copy(5), bad])

    def test_repeated_text_only_scored_once_per_request(self):
        initial = dict(operator="a", station="s", alert="b",
                       versions=[dict(modified=i, facility="4", text="same") for i in range(3)])
        with patch.object(check, "extract", return_value=dict(passenger=[], affected=[], spans=[], digest="hash")) as reader:
            self.assertEqual(len(check.review(initial)), 3)
            self.assertEqual(reader.call_count, 1)
            check.review(initial)
            self.assertEqual(reader.call_count, 2)

    def test_invalid_input_never_invokes_reader(self):
        a = dict(modified=1, facility="7", text="one")
        good = dict(modified=2, facility="7", text="two")
        with patch.object(check, "extract") as reader:
            for bad in [[], [a], [a, a], [a, dict(good, text="")], [a, dict(good, text="a"*1601)],
                        [a, dict(good, text="\ud800")], [a, dict(good, observations=True)], [a] * 7]:
                with self.assertRaises(ValueError):
                    check.review(dict(operator="o", station="s", alert="x", versions=bad))
            reader.assert_not_called()


class ArchiveTests(TestCase):
    def test_no_transfer_claim_from_reused_positives(self):
        groups = change_audit.groups(change_audit.saved())
        self.assertEqual([len(x) for x in groups.values()], [276, 227, 57, 30])
        for group in ("strict", "no overlap detected"):
            s = change_audit.update.roles(groups[group])["passenger"]
            self.assertEqual(change_audit.nv.field.decision(s), "insufficient evidence")
        all_scores = change_audit.update.roles(groups["all"])
        self.assertEqual([all_scores["passenger"][k] for k in ("current_correct", "current_extra",
                          "current_missed", "lost")], [167, 0, 3, 0])
        self.assertTrue(all("body" in x["flags"] for x, _ in groups["all"] if x["expected"]))

    def test_questions_and_removals_recomputed_independently(self):
        rows = change_audit.saved()
        changes, roles = change_audit.transitions(rows)
        self.assertEqual(dict(changes), dict(pairs=146, wording=146, identity=4, with_question=24,
                                             conflicts=1, new_conflicts=1))
        count = Counter()
        for (old, _), (current, _) in zip(rows, rows[1:]):
            if old["id"] == current["id"] and old["facility"] == current["facility"]:
                count.update(set(old["expected"]) - set(current["expected"]))
        self.assertEqual(count.total(), 39)
        self.assertEqual(roles["passenger"]["removed_check"], 36)
        self.assertEqual(roles["passenger"]["missed_removal"], 3)
        self.assertEqual(roles["affected"]["questions"], 0)

    def test_safe_exercise_contains_only_selected_readings(self):
        examples = change_demo.build()
        self.assertEqual(examples, json.loads(change_demo.EXAMPLES.read_bytes()))
        for pair in examples["pairs"]:
            self.assertEqual(set(pair), {"alert", "station", "readings", "gaps"})
        page = change_demo.page(examples)
        self.assertIn(b"connect-src 'none'", page)
        for marker in (b"/api/", b"<textarea", b"fetch(", b"DL1-", b"TR1-", b"pcsk_"):
            self.assertNotIn(marker, page)


class LoopbackTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def request(self, path, body=None, headers=None):
        c = http.client.HTTPConnection(*self.server.server_address, timeout=15)
        try:
            c.request("POST" if body else "GET", path, body, headers or {})
            r = c.getresponse()
            self.assertEqual(r.getheader("Cache-Control"), "no-store")
            return r.status, r.read()
        finally:
            c.close()

    def test_link_from_private_desk_only(self):
        self.assertIn(b'href="/changes"', self.request("/")[1])
        self.assertNotIn(b'href="/changes"', self.request("/", headers={"Host": "nonlocal.invalid"})[1])
        for path in ("/changes", "/changes.css", "/changes.js"):
            self.assertEqual(self.request(path, headers={"Host":"nonlocal.invalid"})[0], 404)

    def test_report_comparison_is_loopback_only(self):
        private = {"Host":"nonlocal.invalid"}
        self.assertIn(b'href="/board"',self.request("/")[1])
        self.assertNotIn(b'href="/board"',self.request("/",headers=private)[1])
        for path in ("/board", "/board.css", "/board.js", "/board-match.js"):
            self.assertEqual(self.request(path)[0],200)
            self.assertEqual(self.request(path,headers=private)[0],404)

    def test_wrong_origin_and_untrusted_inputs_fail_safely(self):
        h = {"X-Desk": "1", "Content-Type": "application/json"}
        self.assertEqual(self.request("/api/changes", b"{}", {**h,"Origin":"http://other.invalid"})[0], 403)
        self.assertEqual(self.request("/api/changes", b"{}", {**h,"Host":"other.invalid"})[0], 404)
        self.assertEqual(self.request("/api/changes", b"{}")[0], 400)
        status, message = self.request("/api/changes", b'{"private":"not for errors"}', h)
        self.assertEqual(status, 400)
        self.assertNotIn(b"not for errors", message)

    def test_rejection_keeps_the_http_status_with_a_delayed_body(self):
        import time
        body = b'{"value":"no echo"}'
        for header, value, expected in (("Host", "other.invalid", 404),
                                         ("Origin", "http://other.invalid", 403),
                                         ("X-Desk", "invalid", 400)):
            with self.subTest(header=header):
                client = http.client.HTTPConnection(*self.server.server_address, timeout=15)
                try:
                    client.putrequest("POST", "/api/changes", skip_host=header=="Host")
                    client.putheader("Content-Type", "application/json")
                    client.putheader("Content-Length", str(len(body)))
                    if header != "X-Desk":
                        client.putheader("X-Desk", "1")
                    client.putheader(header, value)
                    client.endheaders()
                    time.sleep(.025)
                    client.send(body)
                    response = client.getresponse()
                    self.assertEqual(response.status, expected)
                    self.assertNotIn(b"no echo", response.read())
                finally:
                    client.close()
