from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from condition_review import review
from citation_watch import ReviewBook
from semantic_review import Verifier, evaluate
from tools import citation_desk as desk, condition_audit as audit, condition_eval as ev, condition_retest as retest
from tools import review_question as rq, semantic_practice as practice, shift_audit


class Validation(TestCase):
    def test_receipts_and_no_rounded_pass(self):
        results = audit.trials()
        for name, old, current, wrong, miss, passed in [
                ("first_public", 27, 27, 7, 1, False), ("targeted", 18, 40, 1, 0, True),
                ("follow_up", 17, 17, 3, 0, False)]:
            group = results[name]
            self.assertEqual((group["old_hits"], group["hits"], group["false"], group["lost"]),
                             (old, current, wrong, miss))
            self.assertEqual(ev.target(group), passed)
        self.assertFalse(ev.target(dict(lost=1,hits=30,false=0)))
        self.assertFalse(ev.target(dict(lost=0,hits=18,false=1)))
        self.assertTrue(ev.target(dict(lost=0,hits=19,false=1)))

    def test_every_case_is_bound_to_a_frozen_group(self):
        record = json.loads(retest.RECORD.read_bytes())
        groups, totals, errors = retest.grade(record)
        self.assertEqual([groups[s]["n"] for s in retest.SITES], [10, 12, 13, 7])
        self.assertEqual(totals["excluded"], 18)
        self.assertEqual([k for k, v in errors.items() if "false" in v], ["cat-2","cat-3","cat-4"])
        changed = deepcopy(record)
        changed["cat"][0]["scores"][1] = [float("inf"), 0]
        with self.assertRaises(ValueError):
            retest.grade(changed)
        changed = deepcopy(record)
        changed["coach"].pop()
        with self.assertRaises(ValueError):
            retest.grade(changed)
        del record["cata"]
        with self.assertRaises(ValueError):
            retest.grade(record)

    def test_both_trials_ignore_labels_when_scoring_and_reverse_proposals(self):
        q = "Which bus at noon?"
        items = ["Before 11:00 use bus 19.", "From 11:00 use bus 71."]
        for module in (ev, retest):
            requests = []
            def model(question, text):
                requests.append((question, text))
                return 0
            with patch.object(module, "grade", side_effect=AssertionError):
                out = module.calculate({"case": [(q, items)]}, Verifier([model, model]))
            self.assertEqual(requests, [(q, t) for t in items for _ in range(2)])
            self.assertEqual(out["case"][0]["challenge"], [[False, True],[False, False]])

    def test_retention_and_comparison_cost(self):
        counts = audit.diagnostics()
        self.assertEqual([counts[k] for k in ("desk_before", "desk_after", "meaning_before", "meaning_after")],
                         [83,83,91,91])
        self.assertEqual((counts["desk_holds"], counts["meaning_holds"]), (45,45))
        self.assertEqual([counts[k] for k in ("absent", "absent_old_hint", "absent_new_hint", "absent_reconsider")],
                         [624,105,3,10])
        self.assertEqual((counts["absent_context"], counts["absent_condition_warning"]), (102,25))
        self.assertEqual((counts["wrong_condition"], counts["lost_useful"], counts["complete_reconsider"]), (0,0,0))
        self.assertEqual((counts["earlier_useful"], counts["useful"]), (257,263))
        self.assertEqual((counts["prior_full"], counts["now_full"]), (198,204))

    def test_prior_cases_and_private_response(self):
        counts, cases = audit.stations()
        self.assertEqual((counts["before"],counts["after"],counts["before_lines"],counts["after_lines"]), (8,9,39,40))
        self.assertEqual((cases["S01"].preferred, cases["S02"].preferred), ("S1","S2"))
        self.assertEqual(cases["L02"].compare, "L3")
        self.assertIn("part of day", cases["L05"].differences["L7"])
        for case in ("S01","S02","L02"):
            query, lines = rq.examples()[case]
            raw = rq.decision(query, lines, rq.lexical(query, lines)[:2],
                              rq.locked("scenario-scores", rq.SCORES)[case], conditions=True)
            self.assertTrue(raw["manual_review_required"])
            self.assertNotIn(query, json.dumps(raw))
            self.assertEqual(raw["inspect_first"], cases[case].preferred)
        log = StringIO()
        with redirect_stdout(log), patch.object(rq.sys, "argv", ["trip","--conditions","--case","L02"]):
            rq.main()
        self.assertIn("Check travel direction", log.getvalue())
        self.assertIn("Compare · L3", log.getvalue())


class DeskTests(TestCase):
    def setUp(self):
        packet, _ = shift_audit.locked()
        saved = json.loads(shift_audit.RESULT.read_bytes())["collect"]
        self.lookup = lambda row, *_: saved[row["id"]]
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.book = ReviewBook(Path(temp.name)/"test.sqlite", packet["pools"],packet["questions"],"recorded")
        self.addCleanup(self.book.close)
        self.scores = practice.Recorded()
        self.log = []

    def test_context_does_not_trigger_a_second_request_or_approve(self):
        prompts = []
        answers = iter(["orchard01",""])
        def read(prompt):
            prompts.append(prompt)
            return next(answers)
        desk.choices(self.book,"N18",self.lookup,read,self.log.append,self.scores,conditions=True)
        self.assertIn("Related text only", " ".join(self.log))
        self.assertIn("deposit", " ".join(self.log))
        self.assertEqual(len(prompts), 2)
        self.assertIn("VERIFIED", prompts[-1])
        self.assertFalse(self.book.view("N18")["cited"])

    def test_direction_is_explained_but_never_cited_automatically(self):
        answers = iter(["orchard01", "defer"])
        desk.choices(self.book,"N14",self.lookup,lambda _: next(answers),self.log.append,self.scores,conditions=True)
        self.assertIn("origin or destination"," ".join(self.log))
        self.assertIn("orchard02"," ".join(self.log))
        self.assertFalse(self.book.view("N14")["cited"])

    def test_edited_snapshot_rejects_stale_save(self):
        def read(prompt):
            if "choose again" in prompt:
                self.book.event("retire","orchard02",0,False)
                return ""
            return "orchard01"
        with self.assertRaisesRegex(ValueError, "Stale review"):
            desk.choices(self.book,"N14",self.lookup,read,self.log.append,self.scores,conditions=True)
        self.assertFalse(self.book.view("N14")["cited"])

    def test_no_context_line_if_source_was_withdrawn(self):
        q = "Which bus at 13:15?"
        lines = {"a": "Bus 12 until noon.", "b": "Bus 7 from noon."}
        prior = evaluate(q, lines, ["a"], {"a": (-5, -5), "b": (3, 3)})
        with self.assertRaises(ValueError):
            review(q, {"a":lines["a"]}, prior)
