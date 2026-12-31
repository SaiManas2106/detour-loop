import unittest

from request_review import COST, REASON, REQUIRE, PRICE, classify, review, challenge


def check(q, proposed, other, scores=((1, 1), (1, 1))):
    return review(q, {1: proposed, 0: other}, [1], {1: scores[0], 0: scores[1]})


class RequestTest(unittest.TestCase):
    def test_distinguish_ask_from_subject(self):
        for kind, q in [
            (REASON, "Why do I need to pay a fee?"),
            (REASON, "What is the purpose of the surcharge?"),
            (COST, "What would a visitor ticket cost?"),
            (COST, "Will I be charged for a dog?"),
            (COST, "How much must I pay?"),
            (REQUIRE, "What documents do I need to bring to reserve a cabin?"),
            (REQUIRE, "Does a student need a pass?"),
            (REQUIRE, "Is a seat booking required?"),
        ]:
            with self.subTest(q=q):
                self.assertEqual(classify(q).kinds, (kind,))

    def test_other_question_types(self):
        for q in ["How much extra time do I need?", "How much space is there?",
                  "How much advance notice is required?", "How much luggage can I bring?",
                  "Can I charge my phone?", "Where do I pay for parking?", "Can I pay by card?"]:
            self.assertNotIn(COST, classify(q).kinds, q)

    def test_why_does_not_require_a_quote(self):
        q = "Why is there a surcharge for a bike?"
        explanation = "The bike surcharge helps us cover the cost of a rack."
        price = "Bikes cost £3."
        r = check(q, explanation, price)
        self.assertEqual(r.matches, {1: (REASON,), 0: ()})
        self.assertEqual(r.explained, (PRICE,))
        self.assertFalse(r.paired)
        self.assertEqual(r.visible, (1, 0))
        self.assertEqual(challenge(q, explanation, price, (1, 1), (1, 1)), (True, False))
        self.assertEqual(check(q, price, explanation, ((1, 1), (2, 4))).compare, 0)

    def test_cost_amount_differs_from_fee_policy(self):
        r = check("How much are bike tickets?", "A bike fee applies.", "Bicycle tickets cost €4.")
        self.assertEqual(r.matches, {1: (), 0: (COST,)})
        self.assertTrue(r.paired)
        r = check("Is there a bike fee?", "A bike fee applies.", "Bikes are allowed.")
        self.assertEqual(r.matches[1], (COST,))

    def test_currency_and_subject(self):
        for amount in ("40 SEK", "₹30", "£1.50", "two dollars", "€3"):
            r = check("How much is a child ticket?", "Adult tickets cost £3.", "Child tickets cost "+amount+".")
            self.assertEqual(r.matches, {1: (), 0: (COST,)})
        r = check("How much is a bike ticket?", "Bikes are welcome. Dogs cost $2.", "Bicycles travel free.")
        self.assertEqual(r.matches, {1: (), 0: (COST,)})

    def test_free_is_not_always_a_fare(self):
        for text in ("Free WiFi is available.", "Bus trips are not free.", "Access is step-free."):
            r = check("How much does a bus trip cost?", text, "Bus trips cost 30 SEK.")
            self.assertEqual(r.matches[1], ())
            self.assertEqual(r.compare, 0)
            self.assertNotEqual(r.checks.action, "ask")
            self.assertTrue(r.paired)

    def test_document_contrast_and_ambiguous_alternatives(self):
        q = "What documents do I need to make a booking?"
        docs = "You must bring your passport, your address and an email."
        generic = "Booking early is recommended."
        r = check(q, docs, generic, ((-2, -3), (3, 5)))
        self.assertEqual(r.explained, ("booking policy",))
        self.assertIsNone(r.compare)
        self.assertFalse(r.paired)
        self.assertTrue(set(r.scoped.visible) <= set(r.visible))
        self.assertEqual(check(q, generic, docs).compare, 0)
        lines = {1: generic, 2: docs, 3: "Provide ID, a telephone and a payment card."}
        self.assertIsNone(review(q, lines, [1], dict.fromkeys(lines, (1, 1))).compare)

    def test_multiple_requests_keep_both(self):
        q = "Why is there a bike surcharge and how much is it?"
        r = check(q, "The bike surcharge is to cover rack space.", "Bike surcharge is $4.")
        self.assertEqual(r.request.kinds, (REASON, COST))
        self.assertIn(PRICE, r.checks.outside)
        self.assertEqual(r.explained, ())
        self.assertEqual(classify("What is the price and what do I have to show?").kinds, (COST, REQUIRE))

    def test_specific_deadline_and_deposit_survive(self):
        r = check("What paperwork do I need to book in advance?",
                  "Bring a passport, address and card.", "Booking early is recommended.")
        self.assertIn("advance notice", r.checks.missing)
        r = check("Why is there a deposit for a wheelchair?",
                  "Wheelchairs use extra space because of the design.", "Advance booking is required.")
        self.assertIn("deposit", r.checks.missing)

    def test_different_trip_is_not_evidence(self):
        r = check("How much is a ticket on Monday?", "On Sunday tickets cost €2.", "On Monday tickets cost €9.")
        self.assertEqual(r.matches[1], ())
        self.assertEqual(r.compare, 0)
        self.assertTrue(r.paired)

    def test_stale_selection_or_missing_score(self):
        with self.assertRaises(ValueError):
            review("What is the fare?", {1: "Fare is €2."}, [0], {1: (1, 1)})
        with self.assertRaises(ValueError):
            review("What is the fare?", {1: "Fare is €2."}, [1], {})
