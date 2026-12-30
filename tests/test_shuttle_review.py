import json
import unittest

from tools import shuttle_review as trial


class CharlotteTests(unittest.TestCase):
    def test_primary_operator_cluster_and_omissions(self):
        nv = trial.nv
        panel = nv.entries()
        groups = nv.checks(trial.extend(panel))
        self.assertEqual(len(panel), 205)
        self.assertEqual(len(groups["all eligible"]), 8)
        self.assertEqual(len(groups["first per operator/template"]), 7)
        self.assertEqual(len(groups["omit charlotteareatransitsystem"]), 6)
        self.assertEqual(sum(name.startswith("omit ") for name in groups), 5)
        for rows in groups.values():
            counts = nv.totals(rows)["passenger"]
            self.assertEqual(nv.field.decision(counts), "insufficient evidence")
            self.assertEqual((counts["current_extra"], counts["lost"]), (0, 0))

    def test_passage_is_article_copy_without_header_or_footer(self):
        html = ("Both elevators are out of service snippet before article "
                "<p>Both elevators are out of service&nbsp;here.</p> <p>Call 704.336.7433.</p> Footer")
        self.assertEqual(trial.passage(html), "Both elevators are out of service here. Call 704.336.7433.")

    def test_duplicate_or_incomplete_readings_rejected(self):
        with self.assertRaises(ValueError):
            trial.extend(trial.extend([]))
        packet = json.loads(trial.READINGS.read_bytes())
        self.assertTrue(all(len(item["highlights"]) == 1 and not item["places"]
                            for row in packet.values() for item in row["readings"].values()))
        del packet["tyvola"]
        with self.assertRaises(ValueError):
            trial.extend([], packet)
