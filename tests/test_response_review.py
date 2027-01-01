import unittest

import booking_review
from response_review import condition_gap, expand, response


class ResponseReviewTests(unittest.TestCase):
    def test_boarding_is_not_a_booking_window(self):
        day = "If seats are available, you can pay the driver on board."
        self.assertIsNotNone(response("Must I book in advance?", day, (-1, -3)))
        for question in ("How far in advance can I book?", "Must I book online before travel?",
                         "Must I book a vehicle in advance?", "Do I need to book ahead on Monday?",
                         "Do I need to book ahead for route 3?", "How much do I need to pay to book ahead?"):
            self.assertIsNone(response(question, day, (4, 5)), question)
        for text in ("You may buy tickets online.", "You can pay on board only if you reserved in advance.",
                     "You cannot pay the driver on board.", "You can buy tickets on board on Saturdays.",
                     "If you already booked, you may pay the driver on board."):
            self.assertIsNone(response("Must I book ahead?", text, (4, 5)), text)

    def test_action_and_subject_belong_together(self):
        screen = "Simply show your QR code on the phone at the entrance."
        self.assertIsNotNone(response("Do I need to print my ticket?", screen, (1, -2)))
        self.assertIsNone(response("Do I need to print my ticket?", "Please show your passport. Charge your phone.",
                                   (2, 1)))
        for q, a in (
            ("Can I cancel or change my reservation?", "You can call us to cancel your reservation."),
            ("How do I book a City Pass?", "Click here to book your ticket."),
            ("How do I book a Mobility Program ticket?", "Click here to book your ticket."),
            ("Can I take my bike for free?", "Bikes must be secured in the rack."),
            ("Can I take my dog?", "Service dogs only. Dogs must be kept on a leash."),
            ("Can I pay with cash?", "We accept credit card payments only."),
            ("Can I pay by card after boarding?", "You can pay by card before boarding."),
            ("Do I need to print my ticket for lift 3?", "For lift 5 simply show a phone screen.")):
            self.assertIsNone(response(q, a, (3, 5)), q)

    def test_subject_gap_requires_conflicting_evidence(self):
        q = "Can my child travel without an adult?"
        a = "Extra bags must be placed in the luggage compartment."
        self.assertIsNotNone(condition_gap(q, a, (-2, -8)))
        for score in ((0, -9), (-1, -1), (-2, 7)):
            self.assertIsNone(condition_gap(q, a, score))
        for text in ("Yes, children can sit next to the luggage rack.", "Please check with our team.",
                     "Children must sit with an adult. Bags go in the luggage rack."):
            self.assertIsNone(condition_gap(q, text, (-5, -8)))

    def test_visibility_and_multiple_selections(self):
        q = "Do I need to print my booking confirmation?"
        lines = {"a": "Simply show the QR code on your phone to the driver.",
                 "b": "The receipt can be printed after booking."}
        scores = {"a": (1, -2), "b": (-1, -4)}
        for ids in (["a"], ["a", "b"]):
            before = booking_review.review(q, lines, ids, scores)
            after = expand(before, q, lines, scores)
            self.assertEqual(before.visible, after.visible)
            self.assertEqual(before.scoped, after.scoped)
            if len(ids) == 1:
                self.assertTrue(before.paired)
                self.assertFalse(after.paired)
            else:
                self.assertIs(before, after)
