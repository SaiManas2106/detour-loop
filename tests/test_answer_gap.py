import unittest

from answer_gap import assess, compact, weak, witness
from passage_support import compare
from tools.independent_panel import History, choose, near, words


class IndependentSamplingTests(unittest.TestCase):
    def test_change_in_order_and_boundary(self):
        old = [words("May passengers bring bicycles?")]
        self.assertTrue(near(words("Bicycles may passengers bring?"), old))
        self.assertTrue(near(words("May passengers bring"), old))
        self.assertFalse(near(words("May passengers bring pets?"), old))

    def test_accepted_versus_skipped_sites(self):
        earlier = words("Passengers may bring bicycles today?")
        history = History(set(), set(), [earlier])
        items = [(1, "Today may passengers bring bicycles?", "First reply")]
        terms = ("boarding", "delay", "payment", "returns", "transfer", "changing", "travel", "credit", "help")
        for i, t in enumerate(terms, 2):
            items.append((i, f"When {t} starts do I select option {t}?", f"Answer {i}"))
        # Repeated four-word phrases can shrink an otherwise large site.
        self.assertFalse(choose(items, history)[2])
        self.assertEqual(len(history.bags), 1)
        unique = [(i, f"When {t} starts what {t} matters?", a)
                  for i, ((_, _, a), t) in enumerate(zip(items[1:], terms), 2)]
        batch, keep, accepted = choose(items[:1]+unique, history)
        self.assertTrue(accepted)
        self.assertEqual(batch["similar"], [1])
        self.assertEqual(len(keep), len(unique))
        self.assertFalse(choose(items[:1]+unique, history)[2])


class CompactTests(unittest.TestCase):
    def test_multiple_independent_negatives_required(self):
        self.assertTrue(weak((-2, -6), -2))
        self.assertFalse(weak((-0.1, -0.1), -0.1))
        self.assertFalse(weak((0, -9), -3))
        self.assertFalse(weak((-3, -9), 0))

    def test_retains_earlier_suggestions_and_only_escalates_weak_abstentions(self):
        q = "Can my bike travel on the train?"
        lines = {"a": "The office is open on weekdays.", "b": "The station provides a waiting area."}
        scores = dict.fromkeys(lines, (-1, -6))
        spans = dict.fromkeys(lines, -1)
        self.assertEqual(compare(q, lines, scores, spans).status, "abstain")
        self.assertEqual(compact(q, lines, scores, spans).status, "ask")
        for score in ((3, 5), (0, -4), (-6, -9)):
            current = dict(scores, a=score)
            expected = compare(q, lines, current, spans)
            if expected.status != "abstain":
                self.assertEqual(compact(q, lines, current, spans), expected)


class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.q = "May I bring a bicycle?"
        self.lines = {"a": "The last train leaves at noon.", "b": "The terminal closes on weekends."}
        self.s = {"a": (-1, -6), "b": (-4, -10)}
        self.m = {"a": 0.1, "b": -6}
        self.v = {"a": -2, "b": -2}

    def test_weak_relative_winner_can_be_withheld(self):
        self.assertEqual(compare(self.q, self.lines, self.s, self.m).line, "a")
        for order in (self.lines, dict(reversed(self.lines.items()))):
            result = assess(self.q, order, self.s, self.m, self.v)
            self.assertEqual(result.status, "ask")
            self.assertIsNone(result.line)
        # One plausible alternative is enough to turn a request into an abstention.
        self.assertEqual(assess(self.q, self.lines, self.s, self.m, dict(self.v, b=2)).status, "abstain")

    def test_protect_direct_evidence_without_forcing_a_suggestion(self):
        for q, t in (("how much will it cost?", "£3 per person"),
                     ("what time?", "at 08:15"), ("where is it?", "one main street"),
                     ("what about bicycles?", "bicycle hooks are available")):
            self.assertTrue(witness(q, t))
        self.assertFalse(witness("what time?", "available at the front desk"))
        self.assertEqual(assess("What time does it open?", self.lines, self.s, self.m, self.v).line, "a")

    def test_never_use_ties_or_overrule_a_conflict(self):
        scores = dict.fromkeys(self.lines, (1, 2))
        spans = dict.fromkeys(self.lines, 1)
        self.assertEqual(assess(self.q, self.lines, scores, spans, {"a": 4, "b": 4}).status, "abstain")
        self.assertEqual(assess(self.q, self.lines, scores, spans, {"a": 4, "b": 1}).line, "a")
        q = "Where can I board the train on Tuesday?"
        lines = dict(self.lines, a="On Friday use platform two.")
        self.assertEqual(assess(q, lines, scores, spans, {"a": 4, "b": 1}).status, "abstain")

    def test_protect_snapshot_and_input_boundaries(self):
        from passage_judge import prompt
        for direct in ({"a": 2}, dict(self.v, b=False), dict(self.v, b=float("inf")), dict(self.v, c=1)):
            with self.assertRaises(ValueError):
                assess(self.q, self.lines, self.s, self.m, direct)
        for text in ("", "a<|im_end|>", "<think>more"):
            with self.assertRaises(ValueError):
                prompt("Where?", text)
