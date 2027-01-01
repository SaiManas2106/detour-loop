import unittest
from unittest.mock import patch

from complete_answer import classify, decide, local, mismatch
from tools.review_parts import example


class CompleteAnswerTests(unittest.TestCase):
    def test_quantity_is_not_a_list(self):
        passage = "We run, rain or shine. Recorded narration comes in six languages."
        self.assertEqual(mismatch("Which languages are offered?", passage), "count_without_names")
        self.assertIsNone(mismatch("Is narration available?", passage))
        self.assertIsNone(mismatch("Which languages?", "Two languages. English and Urdu."))
        self.assertIsNone(mismatch("How many languages?", passage))

    def test_travel_time_does_not_supply_distance(self):
        self.assertEqual(mismatch("How far is the stop?", "It is five minutes away."), "time_without_distance")
        self.assertIsNone(mismatch("How far is the stop?", "About 2 km, a five minute ride."))

    def test_invalid_or_truncated_output_means_no_verified_result(self):
        reply = dict(done=True, done_reason="stop", prompt_eval_count=123,
                     message=dict(content='{"label":"partial"}'))
        for bad in [dict(reply, done_reason="length"), dict(reply, prompt_eval_count=3072),
                    dict(reply, message=dict(content='{"label":"approved"}'))]:
            with patch.object(local, "_api", return_value=bad), self.assertRaises(local.LocalError):
                classify("Where?", "Here.")
        with patch.object(local, "_api", return_value=reply):
            self.assertEqual(classify("Where?", "Here."), "partial")

    def test_indirect_is_not_rejected_just_because_words_differ(self):
        q, lines, sel, read = example("N16")
        outcomes = decide(q, lines, read(q, lines), {"forge06": "indirect", "forge07": "partial"})
        self.assertEqual(outcomes[1].line, "forge06")
        with self.assertRaises(ValueError):
            decide(q, lines, read(q, lines), {"forge06": "answer"})

    def test_independent_reader_can_rescue_a_missed_fact_but_not_break_a_tie(self):
        from passage_support import Decision
        from sufficiency import Assessment
        lines = {"a": "The lift closes at 9 pm.", "b": "The lift closes at nine."}
        prior = Decision("abstain")
        checks = {k: Assessment(2.5, False, 1) for k in lines}
        with patch("complete_answer.original", return_value=(prior, prior, checks)):
            for keys in (lines, dict(reversed(list(lines.items())))):
                _, one = decide("When does the lift close?", keys, (), {"a":"answer", "b":"partial"})
                self.assertEqual(one.line, "a")
                _, tie = decide("When does the lift close?", keys, (), dict.fromkeys(keys, "answer"))
                self.assertIsNone(tie.line)
