from unittest import TestCase

from booking_review import expand, resolve
from detail_review import review as baseline
from fare_policy import BOOK, NOTICE


class BookingFacts(TestCase):
    def assertMatches(self, question, answer, wrong):
        check = lambda text: resolve(question, text, (BOOK, NOTICE), (1, 8))
        self.assertIsNotNone(check(answer), question)
        for passage in wrong:
            self.assertIsNone(check(passage), passage)

    def test_requirements_are_not_deadlines(self):
        day = "We sell tickets on the day at the ticket office."
        early = "We advise buying tickets early to get the lowest fare."
        window = "You can book up to 14 days in advance."
        self.assertMatches("Do I need a reservation?", "You can board without a reservation.",
                           [early, "You do not need to print out the booking.", "You can reserve online."])
        self.assertMatches("Must I book the train in advance?", day, [window, early])
        self.assertMatches("How far in advance can I book?", window, [day, early,
                           "You can cancel a booking up to 12 hours before travel.",
                           "The ticket is valid for three days from purchase."])
        self.assertMatches("When should I book?", "We recommend booking as soon as possible.",
                           ["We recommend arriving early for your booking.", day])

    def test_wrong_operation(self):
        self.assertMatches("How can I cancel my reservation?", "Call our office to cancel the ticket.",
                           ["You can book a new ticket online.", "The cancellation deadline is noon."])
        self.assertMatches("Can I change my booking?", "You may amend your ticket.",
                           ["You can cancel the ticket.", "You can change your password on the booking site."])
        self.assertMatches("How do I book online?", "You can buy tickets on our website.",
                           ["Please call the office to book a ticket.", "Click to change your online booking."])
        self.assertMatches("How do I fix a mistake in my booking?", "Call us to correct a mistake.",
                           ["Contact us for our current offers."])

    def test_conditions_or_multiple_needs_keep_the_check(self):
        for question, text in (
            ("Must I book parking?", "Shuttle tickets are sold on the day."),
            ("Must students book in advance?", "Students can ride. Adults must book in advance."),
            ("How far in advance can I book on Friday?", "On Saturdays you may book up to three days ahead."),
            ("Can I book in advance under the Harbor scheme?", "You can book in advance under the City scheme."),
            ("Do I need to book route 7?", "You may board route 8 without a reservation."),
            ("Can I book online and how much is it?", "You can book on the website."),
            ("How can I change my booking and get a refund?", "Contact us to change a ticket."),
            ("Why do I need to book?", "Advance booking is required."),
            ("Do I have to book a seat?", "You can board without a reservation."),
            ("What time do I need to arrive for my booking?", "Reservations can be made from 8 am."),
        ):
            self.assertIsNone(resolve(question, text, (BOOK,), (4, 9)), question)

    def test_preserve_non_booking_checks_and_visibility(self):
        q = "Do I need a reservation for the shuttle?"
        a = "You can board without a reservation."
        self.assertIsNone(resolve(q, a, (BOOK, "payment by card"), (3, 4)))
        lines = {"a": a, "b": "The driver can provide a map."}
        scores = {"a": (-1, -2), "b": (-2, -3)}
        before = baseline(q, lines, ["a"], scores)
        self.assertTrue(before.paired)
        after = expand(before, q, lines, scores)
        self.assertFalse(after.paired)
        self.assertEqual(before.visible, after.visible)
        self.assertEqual(before.scoped, after.scoped)
        self.assertIn(BOOK, after.explained)
        for selection in (["b"], ["a", "b"]):
            before = baseline(q, lines, selection, scores)
            self.assertIs(expand(before, q, lines, scores), before)
