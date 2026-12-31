from copy import deepcopy
from unittest import TestCase

from tools import aichi_review as study


class AichiTest(TestCase):
    def test_only_the_complete_visible_page_enters_the_cohort(self):
        old = study.rouen.extend(study.shuttle.extend(study.nv.entries()))
        panel = study.extend(old)
        groups = study.nv.checks(panel)
        self.assertEqual((len(panel), len(old), len(groups["all eligible"]),
                          len(groups["first per operator/template"])), (212, 211, 13, 10))
        self.assertEqual(sum(name.startswith("omit ") for name in groups), 7)
        self.assertEqual(groups["aichilooprailway"], [panel[-1]])
        self.assertEqual(groups["omit aichilooprailway"], study.nv.checks(old)["all eligible"])
        for subset in groups.values():
            counts = study.nv.totals(subset)["passenger"]
            self.assertEqual(study.nv.field.decision(counts), "insufficient evidence")
            self.assertEqual((counts["current_extra"], counts["lost"]), (0, 0))

    def test_diagnostics_cannot_replace_the_primary_page(self):
        packet = study.saved()
        self.assertEqual({key: record["length"] for key, record in packet.items()},
                         {"aichi": 280, "aichi-all": 326, "aichi-pypdf": 349})
        for item in packet.values():
            for reading in item["readings"].values():
                self.assertEqual(reading, dict(passenger=[], affected=[], highlights=[], places=[]))
        for key in packet:
            changed = deepcopy(packet)
            changed[key]["digest"] = "0" * 64
            with self.assertRaises(ValueError):
                study.extend([], changed)
            changed.pop(key)
            with self.assertRaises(ValueError):
                study.extend([], changed)
        with self.assertRaises(ValueError):
            study.extend(study.extend([]))
