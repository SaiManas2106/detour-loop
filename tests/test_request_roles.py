import unittest

from answer_roles import review
from request_review import COST, REASON, REQUIRE


def decision(question, proposal, other, scores=((1, 1), (1, 1))):
    result = review(question, {"item": proposal, "rival": other}, ["item"], dict(zip(("item", "rival"), scores)))
    assert set(result.scoped.visible) <= set(result.visible)
    return result


class AnswerRolesTest(unittest.TestCase):
    def test_form_before_topic(self):
        for kind, q, a in (
            (REASON, "Why do I need to pay a bicycle surcharge?", "The bicycle charge helps us cover the cost of racks."),
            (COST, "How much is the bicycle surcharge?", "The bicycle surcharge is 12 SEK."),
            (REQUIRE, "Do I need to print my ticket?", "Show a digital or paper ticket."),
        ):
            with self.subTest(q=q):
                r = decision(q, a, "Platform access is step-free.")
                self.assertEqual(r.matches["item"], (kind,))
                self.assertFalse(r.paired)

    def test_fee_for_one_subject_is_not_a_fee_for_another(self):
        q = "Is there a charge for a stroller?"
        a = "Strollers are allowed. There is no charge for luggage."
        b = "There is no charge for strollers."
        r = decision(q, a, b)
        self.assertEqual(r.matches, {"item": (), "rival": (COST,)})
        self.assertTrue(r.paired)

    def test_an_amount_requires_a_quote(self):
        q = "How much does a child pass cost?"
        r = decision(q, "Yes, there is a fee for child passes.", "Child passes are £5.")
        self.assertFalse(r.matches["item"])
        self.assertTrue(r.paired)

    def test_single_operation_and_compound_request(self):
        a = "Show the printed pass or digital ticket."
        r = decision("Do I need to print my booking confirmation or may I show it?", a, "Book early.")
        self.assertIn("booking policy", r.explained)
        r = decision("Do I need to print my booking confirmation and how much is it?", a, "Book early.")
        self.assertIn("price or fee", r.checks.missing)
        self.assertTrue(r.paired)

    def test_minimum_is_different_from_maximum(self):
        q = "How many adults are needed to qualify for the group offer?"
        r = decision(q, "A minimum of 12 adults must travel.", "A bus holds a maximum of 40 adults.")
        self.assertEqual(r.matches, {"item": (REQUIRE,), "rival": ()})
        self.assertIn("capacity", r.explained)
        self.assertFalse(r.paired)

    def test_sales_channel_must_fit_the_request(self):
        q = "Where can I buy Cedar tickets?"
        right = "Cedar tickets can be purchased online."
        for distractor in ("Aspen tickets can be purchased online.", "Cancel a Cedar booking online."):
            r = decision(q, right, distractor, ((-1, -3), (2, 4)))
            self.assertFalse(r.paired)
            self.assertEqual(r.matches["rival"], ())
            self.assertEqual(r.visible, ("item", "rival"))
            self.assertTrue(decision(q, distractor, right).paired)

    def test_dont_reverse_a_trip_conflict(self):
        r = decision("When should I arrive on Saturday?", "On Monday arrive an hour early.",
                     "On Saturday arrive 30 minutes ahead.")
        self.assertFalse(r.matches["item"])
        self.assertTrue(r.paired)

    def test_absolute_time_and_departure_offsets_differ(self):
        text = "Arrive 45 minutes before departure."
        self.assertFalse(decision("When should I arrive?", text, "Read the signs.").paired)
        self.assertTrue(decision("What time does the desk open?", text, "Read the signs.").paired)

    def test_card_family_is_not_enough_for_debit(self):
        r = decision("Are debit cards accepted?", "We accept Visa and Mastercard.", "Use the machine.")
        self.assertIn("payment by card", r.checks.missing)

    def test_challenger_must_be_unique(self):
        q = "Is there a charge for luggage?"
        lines = {1: "Read the signs.", 2: "No charge for luggage.", 3: "Luggage costs £3."}
        r = review(q, lines, [1], dict.fromkeys(lines, (0, 0)))
        self.assertIsNone(r.compare)
        self.assertEqual(r.scoped.original.selected, (1,))
