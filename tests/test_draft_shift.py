import unittest

import draft_shift


class ShiftTest(unittest.TestCase):
    def test_compare_draft_decisions_and_list_baseline(self):
        study = draft_shift.exercise()
        self.assertEqual(study["numbers"], {"caught": 2, "unnecessary": 0})
        self.assertEqual(study["context"], {"caught": 4, "unnecessary": 0})
        a, b, control, help_step, exception = study["cases"]
        self.assertEqual(a["omitted"], ["03"])
        self.assertEqual(b["blocked"], ["18"])
        self.assertEqual(control["action"], "match")
        self.assertEqual(help_step["sourceIds"], help_step["draftIds"])
        self.assertEqual(help_step["action"], "restore")
        self.assertEqual(exception["restricted"], ["82"])
        self.assertEqual(exception["action"], "verify")
        self.assertFalse(exception["sourceIds"])

    def test_change_the_words_keep_the_label(self):
        label, lang, src, gloss, _, _, risk = draft_shift.CASES[0]
        self.assertTrue(risk)
        result = draft_shift.assess(label, lang, src, gloss, src, gloss, risk)
        self.assertEqual(result["action"], "match")
        self.assertFalse(result["mismatched"])
