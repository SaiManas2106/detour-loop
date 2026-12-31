from unittest import TestCase
import answer_roles
import detail_review
from tools.detail_panel import sample, earlier


def compare(q, a, b="The ticket office is open.", votes=((2, 4), (-3, -4))):
    args = q, {"one": a, "two": b}, ["one"], dict(zip(("one", "two"), votes))
    before = answer_roles.review(*args)
    after = detail_review.review(*args)
    return before, after


class DetailReviewTest(TestCase):
    def resolved(self, q, a, goal):
        prior, new = compare(q, a)
        self.assertTrue(prior.paired)
        self.assertFalse(new.paired)
        self.assertEqual(new.request.form, goal)
        self.assertTrue(new.explained)
        self.assertEqual(prior.visible, new.visible)
        self.assertEqual(prior.scoped, new.scoped)

    def kept(self, q, a):
        prior, new = compare(q, a)
        self.assertTrue(prior.paired)
        self.assertEqual(new, prior)

    def test_find_redeem_and_prove(self):
        find = "Where can I find my discount code?"
        use = "How do I redeem the discount code?"
        place = "After signing in, find your discount code under Offers."
        steps = "Enter your discount code in the checkout field."
        self.resolved(find, place, "code location")
        self.resolved(use, steps, "code redemption")
        self.kept(find, steps)
        self.kept(use, place)
        self.kept(find, "Sign up to request a discount code via the portal.")
        proof = "What proof do students need for a discount?"
        self.resolved(proof, "Students must show a university ID.", "required proof")
        self.kept(proof, "Students must provide proof.")
        self.kept(proof, "Students can apply online. Seniors must show ID.")

    def test_booking_conditions(self):
        self.resolved("Can I book a ticket on behalf of someone else?",
                      "Yes, use the passenger's name and details.", "purchasing for another passenger")
        self.resolved("Do I need to book before I travel?",
                      "No advance reservations are required.", "advance booking requirement")
        self.resolved("How do I book a vehicle online?",
                      "On the website, select Vehicle, enter the date and confirm.", "booking steps")
        self.kept("How do I change a booking online?", "You can change your seat online.")
        self.kept("How far in advance must I book?", "Booking is essential.")
        self.kept("Can I get a discount if I book a return ticket?", "We offer discounts when booking for groups.")

    def test_strong_but_incomplete_answers(self):
        self.kept("Is breakfast included in the price of a ticket?", "The dining package includes breakfast.")
        self.kept("How much is a ferry ticket?", "Rates vary by the season.")
        self.kept("How much discount do groups get?", "Groups get discounted fares.")
        self.kept("Is there a student discount?", "We offer discounts to seniors and also accept student passes.")
        self.kept("Do you offer a student discount and how much is it?", "Students get discounted tickets.")
        self.kept("How long will the discount code work?", "Enter your discount code in the checkout field.")

    def test_require_a_strong_preference_over_every_rival(self):
        q = "Is there a student discount?"
        a = "Students get discounted fares."
        self.resolved(q, a, "discount availability")
        for other in ((1, 2), (3, -4), (-4, 5), (2, 4)):
            self.assertTrue(compare(q, a, votes=((2, 4), other))[1].paired)
        lines = {"a": a, "b": "The office is open.", "c": "Read the terms."}
        scores = {"a": (2, 4), "b": (-4, -4), "c": (1, 3)}
        for keys, chosen in (("a", "a"), ("abc", "a"), ("abc", "ab")):
            args = q, {k: lines[k] for k in keys}, list(chosen), {k: scores[k] for k in keys}
            self.assertEqual(detail_review.review(*args), answer_roles.review(*args))

    def test_no_position_dependency(self):
        q = "Where do I find the discount code?"
        lines = ["Your discount code is under Offers.", "Ticket prices depend on your journey."]
        scores = [(3, 5), (-1, -3)]
        for order in [(0, 1), (1, 0)]:
            answer = detail_review.review(q, {i: lines[i] for i in order}, [0], dict(enumerate(scores)))
            self.assertFalse(answer.paired)
            self.assertEqual(answer.scoped.original.selected, (0,))

    def test_sampling_matches_original_screen_and_skips_duplicate_text(self):
        self.assertEqual(len(earlier()), 1289)
        rows = [(1, "Do students get a discount?", "Yes, students get reduced fares."),
                (2, "What about children?", "Yes, students get reduced fares."),
                (3, "How do I apply?", "Submit a form."),
                (4, "How do I buy a pass?", "Contact the ticket office.")]
        record, pairs, _ = sample(rows, set())
        self.assertEqual(record["skips"], [[2, "duplicate answer"]])
        self.assertEqual(len(pairs), 3)
        for row, (_, texts) in zip(record["rows"], pairs):
            self.assertEqual(set(texts), {a for _, _, a in rows})
            self.assertEqual({row[k] for k in ("position", "rival_position", "another_position")}, {1, 3, 4})
