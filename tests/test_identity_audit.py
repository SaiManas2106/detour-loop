"""Frozen source diagnostics. No human judgments or live network access."""
from collections import Counter
import json
import unittest
from unittest.mock import patch

from tools import identity_audit as audit, valencia_review as valencia


class StationIdentityTests(unittest.TestCase):
    def test_station_and_printed_number_both_matter(self):
        rows = [[1, 3, {"4": ["A4", True]}],
                [1, 4, {"4": ["A1", True], "1": ["A4", False]}],
                [2, 3, {"1": ["AN", False], "02": ["A2", True]}]]
        counts = audit.identity_report(rows)
        self.assertEqual(counts["stations"], 3)
        self.assertEqual(counts["simulated_other"], 2)
        self.assertEqual(counts["simulated_unknown"], 1)
        self.assertEqual(counts["simulated_same"], 1)
        self.assertEqual(counts["stopped_missing"], 1)
        self.assertEqual(counts["stopped_other"], 1)
        self.assertEqual(counts["stopped_same"], 0)
        self.assertEqual(audit.suffix("A003"), "003")
        self.assertIsNone(audit.suffix("AN"))

    def test_reject_ambiguous_status_and_duplicate_ids(self):
        def extract(*rows):
            return audit.station_records([dict(idLinea=1, estaciones=[dict(idEstacion=2, accesos=rows)])])
        lift = dict(descripcion="Ascensor N° 01: Hall", funcionando=False, nombre=" A4 ")
        other = dict(descripcion="Escalera 1", funcionando=True, nombre="E1")
        self.assertEqual(extract(lift, other), [[1, 2, {"01": ["A4", False]}]])
        for rows in [(lift, lift), (lift | {"funcionando": 0},), (lift | {"descripcion": "Ascensor Norte"},)]:
            with self.assertRaises(ValueError):
                extract(*rows)

    def test_review_uses_direction_holds_without_inventing_a_block(self):
        for result, outcome in [
            (dict(prose=None, directions={"hold": True}), ("unavailable", True)),
            (dict(prose=None), ("unavailable", False)),
            (dict(prose=dict(draft=["7"], blocked=["7"], hold=True)), ("blocked", False)),
            (dict(prose=dict(draft=["7"], blocked=[], hold=True)), ("held", False)),
            (dict(prose=dict(draft=["7"], blocked=[], hold=False)), ("compared", False)),
        ]:
            with patch.object(audit, "inspect", return_value=result) as inspect:
                self.assertEqual(audit.draft_result("Example", "7"), outcome)
                inspect.assert_called_once_with("Example", "Use lift 7.")

    def test_all_original_outages_and_all_drafts_stay_visible(self):
        cases = json.loads(audit.scope.LABELS.read_bytes())
        identity, probes, drafts = audit.summarize(cases, audit.recorded())
        self.assertEqual(identity, Counter(stations=42, simulated_same=95, simulated_other=13,
                                           simulated_missing=7, stopped_same=15, stopped_missing=2,
                                           stations_with_swap=5))
        self.assertEqual(probes["it"]["group"] + probes["es"]["group"], 20)
        self.assertEqual(sum(p["affected"] + p["adjacent_fault"] for p in probes.values()), 0)
        self.assertEqual(drafts["it", "closed"], Counter(direction_hold=2, held=1))
        self.assertEqual(drafts["it", "other"], Counter(direction_hold=4, held=2))
        self.assertEqual(drafts["es", "closed"], Counter(held=17))
        self.assertEqual(drafts["es", "other"], Counter(held=23))

    def test_reject_missing_decisions_and_double_counted_holds(self):
        cases = json.loads(audit.scope.LABELS.read_bytes())
        for field in ("drafts", "probes", "direction_holds"):
            data = audit.recorded()
            row = data["review"]["sarzano-3"]
            if field == "direction_holds":
                row[field].append("1")
            else:
                row[field].pop("3")
            with self.assertRaises(ValueError):
                audit.summarize(cases, data)

    def test_wording_counterfactuals_do_not_enter_the_passage_metrics(self):
        counts = audit.variants(json.loads(audit.scope.LABELS.read_bytes()))
        self.assertEqual(sum(c["appearances"] for c in counts.values()), 160)
        for group, c in counts.items():
            cue = group.split()[-1]
            for version in ("before", "current"):
                self.assertEqual(c[version], c["appearances"] if cue in {"sentence", "adjective"} else 0)
                self.assertEqual(c[version + "_extra"] + c[version + "_passenger"], 0)

    def test_all_four_notices_are_one_operator_and_three_station_groups(self):
        cases = json.loads(valencia.LABELS.read_bytes())
        packet = valencia.verify(cases, json.loads(valencia.RESULTS.read_bytes()))
        self.assertEqual(len(packet), 3)
        self.assertEqual(len({r["event"] for r in cases}), 1)
        for item in packet.values():
            for reading in item["readings"].values():
                self.assertEqual((reading["affected"], reading["passenger"]), ([], []))
        packet.pop("fgv-alameda")
        with self.assertRaises(ValueError):
            valencia.verify(cases, packet)
