from unittest import TestCase

from fare_policy import classify, review, PRICE, BOOK, CARD, NOTICE


def check(question, a, b, scores=((1, 1), (1, 1))):
    return review(question, {1: a, 0: b}, [1], dict(zip((1, 0), scores)))


class PolicyTest(TestCase):
    def contrast(self, q, right, wrong):
        yes, no = check(q, right, wrong), check(q, wrong, right)
        self.assertTrue(yes.matches[1])
        self.assertFalse(yes.matches[0])
        self.assertFalse(yes.paired)
        self.assertTrue(no.paired)
        self.assertIn(0, no.visible)
        for result in (yes, no):
            self.assertEqual(result.visible[:len(result.scoped.visible)], result.scoped.visible)
            self.assertEqual(result.scoped.original.selected, (1,))

    def test_discount_exists_or_amount(self):
        offer = "Students can get reduced fares."
        amount = "Students get a 40% discount."
        self.contrast("How much is the student discount?", amount, offer)
        self.contrast("Do students get a discount?", offer, "Seniors can get reduced fares.")
        result = check("Is there a student discount?", "Rates are posted online.", offer)
        self.assertEqual(result.checks.action, "expand")
        self.assertIn(PRICE, result.checks.outside)
        self.assertEqual(result.checks.cues[PRICE], (0,))

    def test_cannot_use_another_group_or_disconnected_amount(self):
        q = "How much is the student discount?"
        for text in ("Students can apply. Seniors get a 30% discount.",
                     "Students get a discount. Regular tickets cost £3.",
                     "Students get a discount but groups get 30% off."):
            self.assertFalse(check(q, text, "See staff.").matches[1])

    def test_application_eligibility_proof(self):
        self.contrast("Who qualifies for a reduced fare?", "Riders aged 65 or older are eligible.",
                      "We offer a reduced fare.")
        self.contrast("What ID do I need for the student discount?", "Students must show a university ID.",
                      "Students get a reduced fare.")
        self.contrast("How do I apply for a discounted fare?", "Complete the discount application.",
                      "Visitors can pay a reduced fare.")
        self.contrast("Do I qualify for the student discount?", "College students are entitled to discounted travel.",
                      "Students are eligible for free lockers.")

    def test_inclusion_and_exclusion_need_the_object(self):
        q = "Is parking included in the fare?"
        self.contrast(q, "Parking is not included.", "Parking is far away. Lunch is included.")
        self.contrast(q, "Your fare covers parking.", "The parking pass covers lunch.")
        self.contrast("Does the ticket include insurance?", "Insurance is sold separately.", "The ticket includes tax.")

    def test_booking_window_is_not_a_boarding_time(self):
        self.contrast("How far in advance must I book?", "Book at least two days in advance.",
                      "Book today and arrive two hours early.")
        self.contrast("How many weeks in advance can I reserve a seat?", "Seats go on sale six weeks before travel.",
                      "Spaces are limited.")
        self.assertIsNone(classify("When do I arrive for my booked departure?"))

    def test_required_versus_optional(self):
        self.contrast("Is a reservation necessary?", "Booking is not required.",
                      "You can change your booking online.")

    def test_booking_action_and_conditional_background(self):
        self.assertIsNone(classify("If I buy a ticket, can I pay individually?"))
        self.assertIsNone(classify("If I purchase online, must I visit the office?"))
        a = "You can change a booking online."
        b = "You can cancel a booking in the app."
        self.contrast("Can I change my booking?", a, b)
        self.contrast("Can I cancel my booking?", b, a)
        self.assertIsNone(classify("Can I cancel or change a booking?"))

    def test_no_card_is_a_constraint(self):
        q = "I don't have a credit card. Can I make a reservation?"
        yes = check(q, "Call us to pay cash.", "Enter a credit card to reserve.")
        self.assertEqual(set(yes.explained), {BOOK, CARD})
        self.assertFalse(yes.paired)
        self.assertTrue(check(q, "Reserve a place online.", "Read the timetable.").paired)

    def test_keep_explicit_other_demands(self):
        q = "Is there a discount and how far in advance must I book?"
        self.assertIsNone(classify(q))
        self.assertIn(NOTICE, check(q, "We offer discounts.", "Book online.").checks.missing)
        self.assertIsNone(classify("Why are discounts unavailable?"))
        self.assertIsNone(classify("Is a bicycle included? How much does it cost?"))

    def test_trip_mismatch_does_not_create_evidence(self):
        q = "Do students get a discount on Monday?"
        self.assertFalse(check(q, "Students get discounted tickets on Sunday.", "See staff.").matches[1])
        self.assertFalse(check("Can I book tomorrow?", "Bookings are available today.", "See staff.").matches[1])

    def test_independent_comparison_is_kept(self):
        r = check("Do students get a discount?", "Students can get reduced fares.",
                  "Ask for the student discount.", ((-3, -4), (3, 5)))
        self.assertTrue(r.paired)
        self.assertFalse(r.explained)

    def test_do_not_guess_between_two_plausible_sources(self):
        q = "Can I change my reservation?"
        lines = {1: "Your booking is confirmed.", 2: "Change bookings online.", 3: "Change bookings by phone."}
        r = review(q, lines, [1], dict.fromkeys(lines, (0, 0)))
        self.assertIsNone(r.compare)

    def test_no_model_or_advice_on_stale_selection(self):
        with self.assertRaises(ValueError):
            review("Can I book?", {"a": "Booking is optional."}, ["b"], {"a": (1, 1)})
