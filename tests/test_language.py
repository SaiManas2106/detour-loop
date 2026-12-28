"""Invariants and disclosure checks in addition to the scored message sets."""
import json
import unittest

import desk
import engine
from language import references


class PassengerReaderTests(unittest.TestCase):
    def test_instruction_steps_are_not_equipment_ids(self):
        for text,expected in [
            ("1. Use the adjacent elevator\n2. Cross the street.",[]),
            ("Take the garage elevators. \r\n 2. Take elevator 3 down.",["3"]),
            ("1. Go to the elevators. 2. Use lift 7 instead.",["7"]),
            ("Please use the lift\n12) Turn left toward platform 8.",[]),
            ("Go to elevator\n12 to reach the bus stop.",["12"]),
            ("Take lift 2. Turn left.",["2"]),
            ("1. Use elevator 2.\n2. Take elevator 3.",["2","3"]),
        ]:
            with self.subTest(text=text):
                self.assertEqual([x["to"] for x in references(text)],expected)

    def test_equipment_letters_require_context_and_preserve_offsets(self):
        for text,expected in [
            ("To board, take garage elevators (G1 or G2) at Exit B1.",["G1","G2"]),
            ("Go to elevator S02 then use lift A-3.",["S02","A3"]),
            ("Lift (P1 or P2) is unavailable. Use the ramp.",[]),
            ("Use the lift at exit D2 for bus R2.",[]),
            ("Do not use elevator S1. Take elevator S01.",["S01"]),
            ("Go to Gate A1 or B2. Board the 2 Line.",[]),
            ("Take elevator G1 or G2, not the escalator.",["G1","G2"]),
            ("Elevators G1 and G2 are both out of service.",[]),
            ("Take lift P01 and follow signs to exit P1.",["P01"]),
        ]:
            with self.subTest(text=text):
                refs=list(references(text))
                self.assertEqual([x["to"] for x in refs],expected)
                self.assertEqual([text[x["offset"]:x["offset"]+x["length"]].replace("-","") for x in refs],expected)

    def test_instruction_and_landmark_minimal_pairs(self):
        examples=[
            ("Use the lift marked 007 to go down.",["007"]),
            ("Go left at lift 007 for the stairs.",[]),
            ("The lift by exit 7 is closed. Take lift 8.",["8"]),
            ("Lift 5 and lift 6 are both out today.",[]),
            ("Take elevator 4, number 7 bus to the airport.",["4"]),
            ("Use elevator 86 by the square while the other one is locked.",["86"]),
            ("Take elevator 91 instead of lift 92.",["91"]),
            ("Instead of using lift 91, which is awaiting a part, take lift 92.",["92"]),
            ("Take lift 92 after repairs are complete.",[]),
            ("Use lift 09; leave lift 08 for the maintenance crew.",["09"]),
        ]
        for text,expected in examples:
            with self.subTest(text=text):
                self.assertEqual([r["to"] for r in references(text)],expected)

    def test_no_lost_previously_found_targets(self):
        before=desk.read("language-passenger.json")["sets"]
        after=desk.read("language-regression.json")["sets"]
        for name, old in before.items():
            now=after[name]
            self.assertEqual(now["sample_sha256"],old["sample_sha256"])
            self.assertEqual(now["cases"],old["cases"])
            for a,b in zip(old["details"],now["details"],strict=True):
                self.assertEqual((a["id"],a["expected"]),(b["id"],b["expected"]))
                self.assertLessEqual(set(a["upgraded"]) & set(a["expected"]),set(b["upgraded"]),a["id"])
        self.assertEqual(after["passenger-eval"]["metrics"]["upgraded"]["exact"],80)

    def test_vertical_direction_does_not_override_an_outage(self):
        for text,expected in [
            ("Ride lift 312 down, then lift 314 up.", ["312","314"]),
            ("Lift 312 is down, use lift 314.", ["314"]),
            ("Use elevator 110 to street level, then 111 to cross under the road.", ["110","111"]),
            ("Take elevator 125, then a bus, then 129 to reach the terminal.", ["125"]),
            ("Take bus 125, then 129 to reach the terminal.", []),
            ("Use lift 121 to reach gate 27. Then 128 to enter the hall.", ["121"]),
            ("Use lift 112, then 5 minutes to the stop.", ["112"]),
            ("Lift 310 is being repaired. Take elevator 311 down.", ["311"]),
        ]:
            with self.subTest(text=text):
                self.assertEqual([x["to"] for x in references(text)],expected)

    def test_status_attachment_stops_at_new_subject(self):
        for text,expected in [
            ("Elevator 10 from the bridge to the mezzanine is out of service. Use elevator 11.", ["11"]),
            ("Elevator 11 (platform 3 to street) is unavailable. Use the other exit.", []),
            ("Lift 10 connecting levels 1 and 2 is closed. Ride lift 12.", ["12"]),
            ("Use lift 11 from the plaza while the south exit is closed.", ["11"]),
            ("Use lift 11 to reach the concourse because lift 12 is closed.", ["11"]),
            ("Take elevator 110 to the trains. The accessible toilet is unavailable.", ["110"]),
            ("Lift 64, the lift at exit D serving the concourse, remains out of service.", []),
            ("Take lift 64, the lift at exit D, to reach platform 3.", ["64"]),
            ("Take lift 64, the elevator at exit D, while lift 8 is closed.", ["64"]),
        ]:
            with self.subTest(text=text):
                self.assertEqual([x["to"] for x in references(text)],expected)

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
        self.assertEqual(studies["agency"]["whole-first"]["cases"],57)
        self.assertEqual(studies["agency"]["network-first"]["fp"],1)
        for scores in studies["agency"].values():
            self.assertEqual(set(scores),{"cases","exact","tp","fp","fn","precision","recall"})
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
