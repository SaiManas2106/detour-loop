"""Cross-check the replay with the exact source version and the recorded lookups."""
from copy import deepcopy
import json
from unittest import TestCase, mock

from tools import citation_page as page


class CitationPageTests(TestCase):
    def test_trace_includes_scripted_editor_and_both_phases(self):
        record = json.loads(page.RUN.read_bytes())
        page.verify(record)
        self.assertEqual(len(record["report"]["evidence"]), 5)
        self.assertEqual(record["report"]["reopened"], ["pierQ07", "pierR02"])

    def test_tampered_captures_and_claims_fail(self):
        record = json.loads(page.RUN.read_bytes())
        replay = dict(record["report"], mode="recorded")
        with mock.patch.object(page.run, "exercise", return_value=replay):
            for key, value in (("mode", "recorded"), ("reopened", []), ("unanswered", []),
                               ("duplicate_reminders", 1), ("stale_refused", 1), ("reused", 4)):
                with self.subTest(key=key), self.assertRaises(ValueError):
                    page.verify(dict(record, report={**record["report"], key: value}))
            for key, value in (("files_digest", "changed"), ("revision", "main"), ("private", "extra")):
                with self.subTest(key=key), self.assertRaises(ValueError):
                    page.verify({**record, key: value})
            changed = deepcopy(record)
            changed["report"]["evidence"]["pierQ07"]["meaning"].reverse()
            with self.assertRaises(ValueError):
                page.verify(changed)

    def test_portable_data_and_controls(self):
        data = page.build()
        self.assertEqual(len(data["cases"]), 85)
        self.assertEqual(len(data["documents"]), 108)
        self.assertEqual(data["totals"], dict(text=43, local=43, meaning=51, hybrid=47, ties=48))
        body = page.page(data).decode()
        self.assertIn("connect-src 'none'", body)
        self.assertNotRegex(body, r"@CSS@|@JS@|@POLICY@|@DATA@|<form|<input|fetch\(|localStorage|sprite\.internal")
        data["documents"]["pier07"] = "</script>extra<script>"
        self.assertNotIn("</script>extra<script>", page.page(data).decode())
