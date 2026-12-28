"""Invariants and disclosure checks in addition to the scored message sets."""
import json
import unittest

import desk
import engine
from language import references


class PassengerReaderTests(unittest.TestCase):
    def test_exact_unicode_evidence(self):
        wording = "🛗 To exit, take EL-005X or EL 502. Do not use EL-503."
        refs = list(references(wording, "EL-004"))
        self.assertEqual([r["to"] for r in refs], ["EL005X", "EL502"])
        self.assertEqual([r["use"] for r in refs], ["exit", "exit"])
        self.assertEqual([wording[r["offset"]:r["offset"] + r["length"]]
                          for r in refs], ["EL-005X", "EL 502"])

    def test_identifier_namespaces_are_distinct(self):
        rows = [dict(lift=lift, id=i, modified=1, start=1, end=3, text=text)
                for i, (lift,text) in enumerate([
                    ("EL-044","Take EL 045X."),("EL045X","Use el044."),
                    ("044","Take lift 045."),("45","")])]
        check = engine.inspect(rows,2)
        self.assertEqual(check["status"], "loop")
        self.assertEqual(check["unverified"], ["045"])
        self.assertEqual({(r["from"],r["to"]) for r in check["conflicts"]},
                         {("EL044","EL045X"),("EL045X","EL044")})
        self.assertEqual(rows[0]["lift"],"EL-044")

    def test_negated_and_crew_actions(self):
        wording = ("Workers will check lift 123. Do not use lift 124, take lift 125. "
                   "Use the ramp beside lift 126. Use lift 127 down to the tram.")
        self.assertEqual([r["to"] for r in references(wording)], ["125","127"])

    def test_public_evidence_includes_no_test_directions_or_answers(self):
        studies=desk.public_studies()
        self.assertNotIn("raw",studies["forecast"])
        evidence=json.dumps(studies["language"])
        for field in ("details","references","failed_ids","expected"):
            self.assertNotIn('"'+field+'"',evidence)
        for key in ("external-test","external-dev","passenger-eval","english-final"):
            self.assertNotIn(key,studies)
        self.assertEqual(studies["language"]["english-test"]["first"]["exact"],32)
        self.assertEqual(studies["language"]["english-final"]["first"]["exact"],35)

    def test_displayed_difficulty_split_and_failure(self):
        sample=desk.read("language-passenger.json")["sets"]["passenger-eval"]
        details=sample["details"]
        self.assertEqual([sum(d["expected"]==d["upgraded"] for d in group)
                          for group in (details[:40],details[40:])],[35,28])
        bell=next(d for d in details if d["id"]=="ride-048")
        self.assertEqual(bell["expected"],[])
        self.assertEqual(bell["upgraded"],["EL51Y","EL51Z"])
        self.assertEqual(sample["metrics"]["upgraded"]["tp"],50)
