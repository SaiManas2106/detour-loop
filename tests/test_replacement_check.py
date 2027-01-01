import unittest

from passage_support import Decision
from replacement_check import replacement, withdraw
from sufficiency import Assessment
from tools.review_parts import example


class ReplacementTests(unittest.TestCase):
    def setUp(self):
        self.old = Decision("inspect", "a")
        self.next = Decision("inspect", "b")
        self.prior = {"a": Assessment(3, False, 0), "b": Assessment(-.2, False, 0),
                      "c": Assessment(-.5, False, 0)}

    def test_only_a_lost_citation_triggers_a_request(self):
        remain = {k: v for k, v in self.prior.items() if k != "a"}
        new = replacement(self.old, "a", self.next, self.prior, remain)
        self.assertEqual((new.status, new.line), ("ask", None))
        self.assertIs(replacement(self.next, "a", self.next, self.prior, remain), self.next)
        self.assertIs(replacement(Decision("ask"), "a", self.next, self.prior, remain), self.next)

    def test_no_jump_to_third_line_or_request_if_another_line_is_plausible(self):
        self.prior["c"] = Assessment(1, False, 0)
        new = replacement(self.old, "a", self.next, self.prior, {k: self.prior[k] for k in "bc"})
        self.assertEqual((new.status, new.line), ("abstain", None))

    def test_keep_a_supported_alternative_even_after_a_large_drop(self):
        self.prior["b"] = Assessment(.3, False, 0)
        new = replacement(self.old, "a", self.next, self.prior, {k: self.prior[k] for k in "bc"})
        self.assertIs(new, self.next)

    def test_reject_revisions_disguised_as_withdrawals(self):
        for left in ({"b": self.prior["b"]}, self.prior, {"b": self.prior["a"], "c": self.prior["c"]}):
            with self.assertRaises(ValueError):
                replacement(self.old, "a", self.next, self.prior, left)

    def test_unchanged_request_and_no_reuse_of_removed_source(self):
        for name in ("N16", "N54"):
            q, lines, _, read = example(name)
            for k in lines:
                _, reference, candidate = withdraw(q, lines, read(q, lines), k)
                self.assertNotEqual(candidate.line, k)
                if reference.status == "ask":
                    self.assertEqual(reference, candidate)
