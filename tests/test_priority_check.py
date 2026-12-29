import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO

from tools import priority_check as study


class TestFirstReadings(unittest.TestCase):
    def setUp(self):
        self.rows = study.audit.read("assistance-priority")
        self.readings = study.audit.read("assistance-priority-results")

    def test_instruction_and_optional_queues_preserve_all_previous_hits(self):
        result = study.measure(*study.select(self.rows, self.readings,
                                             lambda r: r["mode"] in ("surface", "air")))
        self.assertEqual((result["lost"], result["gained"], result["leave_one"]), (0, 0, [0, 0]))
        self.assertEqual([result[k]["holds"] for k in ("before", "current")], [0, 3])
        self.assertEqual([result[k]["false_prompts"] for k in ("before", "current")], [6, 5])
        self.assertEqual(result["current"]["useful_prompts"], 3)
        self.assertEqual(result["current"]["false_holds"], 0)

    def test_reject_prompt_duplicates_unpaired_cases_and_changed_lifts(self):
        for mistake in ("prompt", "warning", "unpaired", "order"):
            altered = deepcopy(self.readings)
            current = altered["scores"]["current"]
            if mistake == "prompt":
                with_hold = next(p for p in current if p["conditions"])
                altered["prompts"]["current"][with_hold["id"]] = [0, 5]
            elif mistake == "warning":
                current[0]["warned"].append("77")
            elif mistake == "unpaired":
                altered["prompts"]["before"].clear()
            else:
                current.reverse()
            with self.subTest(mistake=mistake), self.assertRaises(ValueError):
                study.guard(self.rows, altered)

    def test_reciprocal_roles_are_not_evidence_of_correct_directions(self):
        rows, packet = study.select(self.rows, self.readings, lambda r: r["mode"] == "associated")
        self.assertEqual(len(rows), 1)
        stream = StringIO()
        with redirect_stdout(stream):
            study.alternating(rows, packet["scores"])
        self.assertEqual(stream.getvalue().count("excluded from metrics"), 2)
        with self.assertRaises(ValueError):
            study.alternating([dict(rows[0], section="new")], packet["scores"])
        packet["scores"]["before"][0]["proposals"] = []
        with self.assertRaises(ValueError):
            study.alternating(rows, packet["scores"])
