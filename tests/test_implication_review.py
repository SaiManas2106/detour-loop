from unittest import TestCase

from implication_review import evidence


class TransactionEvidence(TestCase):
    def test_action_answers_a_different_form_of_question(self):
        for question, reply in (
            ("Can I book online?", "Visit our website to purchase a ticket."),
            ("Can I book online?", "All reservations must be made by phone."),
            ("Do I need to book?", "Walk-ups are welcome when space permits."),
            ("Can I buy tickets on the day?", "Visit the ticket office on arrival to buy tickets."),
            ("Do I need to print my ticket?", "Simply show the QR code on your phone."),
            ("Can I book for someone else?", "Enter their name in the form."),
            ("Can I book several seats?", "Choose the number of seats on the summary page."),
        ):
            self.assertIsNotNone(evidence(question, reply), question)

    def test_do_not_extend_an_instruction_beyond_its_terms(self):
        for question, reply in (
            ("How far in advance can I book?", "Walk-ups are welcome."),
            ("Can I book multiple vehicles?", "Select the number of passengers."),
            ("Where can I buy tickets?", "Only residents can purchase tickets on the website."),
            ("Can I book online?", "Visit their website to book a tour."),
            ("Will I save money by booking online?", "Visit the website to purchase tickets."),
            ("How do I change my booking?", "Visit the website to purchase tickets."),
            ("Can I book by phone?", "Book online for instant confirmation."),
            ("Must I print my ticket?", "Simply show a phone and a printed copy."),
            ("How do I book online?", "You can book online."),
        ):
            self.assertIsNone(evidence(question, reply), question)
