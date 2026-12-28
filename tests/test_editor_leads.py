"""Check adverse routes and facts in the experimental editorial search."""
import unittest
from editor_leads import select
from tools.wide_eval import DATA, load, json


def pick(query, *lines):
    docs = {str(i): dict(station="sample", text=v) for i, v in enumerate(lines)}
    return [r["id"] for r in select(query, docs, [{"id": k} for k in docs])]


class LeadTests(unittest.TestCase):
    def test_outage_and_direction_are_different_requests(self):
        rows = ("Lift Z6 to platform 4 is out of service.",
                "Take the ramp to platform 4 for step-free access.")
        self.assertEqual(pick("Which step-free route goes to platform 4?", *rows), ["1"])
        self.assertEqual(pick("Which lift Z6 outage affects platform 4?", *rows), ["0"])
        self.assertEqual(pick("Should I take lift Z6 to platform 4?", *rows), [])

    def test_do_not_suggest_out_of_service_rows(self):
        for phrase in ("closed", "unavailable", "under repair", "not working",
                       "out of order", "out of service"):
            self.assertEqual(pick("Can I use lift B3?", "Lift B3 is " + phrase), [])

    def test_delay_is_not_cancellation(self):
        self.assertEqual(pick("Voucher for a delayed train?",
                              "Get vouchers for cancelled trains."), [])

    def test_card_vs_cash(self):
        self.assertEqual(pick("Can I use my bank card at the east office?",
                              "Load a fare card with cash at the east office."), [])

    def test_reference_regression(self):
        for split in ("dev", "test"):
            docs, queries, _ = load(split)
            hits = json.loads((DATA / f"wide-{split}-hits.json").read_bytes())["hits"]
            for q in queries:
                pool = {k: d for k, d in docs.items() if d["station"] == q["station"]}
                picks = select(q["query"], pool, hits[q["id"]])
                self.assertEqual(sorted(r["id"] for r in picks), sorted(q["expected"]), q["id"])
