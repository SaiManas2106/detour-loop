from unittest import TestCase
from unittest.mock import patch
import json

import local_reader as local
import outage_reader as model


class OutageReaderTests(TestCase):
    def answer(self, role):
        return dict(done=True, done_reason="stop", model=local.MODEL, prompt_eval_count=400,
                    message={"content": json.dumps({"role": role})})

    def test_one_question_per_code_and_repeat_handling(self):
        prompts = model.contexts("Lift 8 is closed. Use lift 9 or 10. Use lift 9 or 10.")
        self.assertEqual(prompts, {"8": ["Lift [[8]] is closed."],
                                   "9": ["Use lift [[9]] or 10."], "10": ["Use lift 9 or [[10]]."]})
        self.assertNotIn("[[1]]", model.contexts("Use lift 09 near [[1]].")["09"][0])

    @patch("local_reader._api")
    def test_no_desk_fallback_or_silent_veto(self, api):
        api.side_effect = [self.answer("OTHER"), self.answer("USE")]
        self.assertEqual(model.infer("Use lift 7. Lift 8 is broken.")["model"], ["8"])
        self.assertEqual(api.call_count, 2)
        self.assertEqual(api.call_args.args[1]["format"], model.SCHEMA)

    @patch("local_reader._api")
    def test_failure_empty_and_incomplete(self, api):
        self.assertEqual(model.infer("Use the lift at exit 5.")["votes"], {})
        api.assert_not_called()
        for result in (self.answer("7"), dict(self.answer("USE"), done=False),
                       dict(self.answer("USE"), prompt_eval_count=2048)):
            api.return_value = result
            reading = model.infer("Use elevator 7.")
            self.assertTrue(reading["failure"])
            self.assertEqual(reading["votes"], {"7": "FAILED"})
            self.assertEqual(reading["model"], [])
