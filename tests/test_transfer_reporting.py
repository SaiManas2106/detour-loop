from unittest import TestCase

from tools.agency_transfer import score
from tools.layout_transfer import METHODS


def case(expected, new, old):
    return dict(id="one", agency="Test", expected=expected, layout=new,
                linear=old, mention_linear=old, structured=old, groups=old)


class TransferMetricsTest(TestCase):
    def passed(self, row):
        return score([row], METHODS)["methods"]["layout"]["passes_on_sample"]

    def test_equal_counts_can_hide_a_lost_link(self):
        self.assertFalse(self.passed(case(["A", "B"], ["B"], ["A"])))

    def test_controls_cannot_qualify(self):
        self.assertFalse(self.passed(case([], [], [])))
        self.assertFalse(self.passed(case(["A"], [], [])))

    def test_precise_boundary(self):
        correct = list(map(str, range(19)))
        self.assertTrue(self.passed(case(correct, correct + ["Z"], correct)))
        self.assertFalse(self.passed(case(correct, correct + ["Z", "Q"], correct)))

    def test_loss_against_any_previous_reader(self):
        row = case(["A", "B"], ["B"], ["B"])
        row["structured"] = ["A", "B"]
        self.assertFalse(self.passed(row))
