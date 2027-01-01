import unittest

from fact_evidence import decide, examine


class FactEvidenceTests(unittest.TestCase):
    def test_exact_source_offsets(self):
        passage = "Café stop.\nLuggage is stored in the rear hold. Keep your receipt."
        result = examine("Where is my baggage stored?", passage)
        self.assertEqual(result.state, "candidate_sentence")
        self.assertEqual(result.kind, "storage")
        self.assertEqual(passage[slice(*result.span)], "Luggage is stored in the rear hold.")

    def test_distinct_answer_types(self):
        for question, passage, kind in [
            ("When does it leave?", "Departure at 17:20.", "timing"),
            ("How long is the pass valid?", "It lasts five calendar years.", "interval"),
            ("How much does luggage cost?", "Bags cost £5.", "amount"),
            ("How can I contact the office?", "Call our staff.", "contact"),
            ("How many bikes can I take?", "Two bicycles per person.", "quantity"),
            ("Are pets allowed?", "Dogs are permitted.", "policy")
        ]:
            with self.subTest(question=question):
                result = examine(question, passage)
                self.assertEqual((result.kind, result.state), (kind, "candidate_sentence"))

    def test_no_borrowing_a_different_fact(self):
        for q, t, state in [
            ("Where is my bag stored?", "You may take two bags.", "fact_missing"),
            ("Are there luggage fees?", "Please see our baggage page.", "referral_only"),
            ("May children travel alone?", "Yes, food is allowed onboard.", "subject_missing"),
            ("Where is luggage stored?", "Two bags are allowed. Bicycles are stored under the coach.",
             "different_fact_subject"),
            ("How much does luggage cost?", "You can bring two bags but bicycles cost $5.",
             "different_fact_subject"),
            ("Are restrooms accessible?", "Restrooms are available on the train.", "access_unverified")
        ]:
            with self.subTest(q=q):
                result = examine(q, t)
                self.assertEqual(result.state, state)
                self.assertFalse(result.span)

    def test_veto_does_not_promote_a_rival_or_create_a_request(self):
        lines = {"a": "You may take two bags.", "b": "The driver can help."}
        signals = ({"a": (4, 8), "b": (-4, -8)}, {"a": 6, "b": -6},
                   {"a": 5, "b": -5}, {"a": .9, "b": .5})
        result, evidence = decide("Where is luggage stored?", lines, signals)
        self.assertEqual((result.line, result.status), (None, "abstain"))
        self.assertEqual(evidence.state, "fact_missing")
