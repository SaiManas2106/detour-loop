from unittest import TestCase
from unittest.mock import patch

import focused_reader as reader
import local_reader as local


class FocusedReaderTests(TestCase):
    def test_select_one_target_across_all_mentions(self):
        text = "Lift 8 is closed. Use lifts (09 or 10). Take lift 09 to exit 09."
        self.assertEqual(reader.highlight(text, "09"),
                         "Lift 8 is closed. Use lifts ([[09]] or 10). Take lift [[09]] to exit 09.")
        with self.assertRaises(ValueError):
            reader.highlight(text, "9")

    def test_remove_pretend_markers(self):
        self.assertEqual(reader.highlight("Use lift 4. [[5]]", "4"), "Use lift [[4]].   5  ")

    @patch("local_reader._api")
    def test_accept_only_complete_boolean(self, api):
        for content, expected in [('{"use": true}', 'USE'), ('{"use": false}', 'OTHER'),
                                  ('{"use": 1}', 'FAILED'), ('{"use": "true"}', 'FAILED'),
                                  ('{"use": true, "note": "n"}', 'FAILED')]:
            api.return_value = dict(done=True, done_reason="stop", model=local.MODEL,
                                    message={"content": content}, prompt_eval_count=120)
            result = reader.infer("Take lift 4.")
            self.assertEqual(result["votes"], {"4": expected})
            self.assertEqual(result["combined"], ["4"])
