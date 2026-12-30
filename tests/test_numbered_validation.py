"""Checks on archived evidence plus small artificial counterexamples to scoring errors."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import numbered_validation as v


def item(key, truth, old, current, owner="agency"):
    return v.Entry(key, owner, "pattern", "primary", [[truth, []], [old, []], [current, []]])


class NumberedValidationTests(unittest.TestCase):
    def test_no_claim_when_every_primary_record_is_a_control(self):
        rows = v.entries()
        self.assertEqual(len(rows), 205)
        groups = v.checks(rows)
        primary = groups["all eligible"]
        self.assertEqual({r.operator for r in primary}, {
            "c2c", "htm", "detroittransportationcorporation", "ferrocarrilsdelageneralitatvalenciana"})
        self.assertEqual(len(primary), 6)
        self.assertEqual(len(groups), 10)
        self.assertEqual(len(groups["omit ferrocarrilsdelageneralitatvalenciana"]), 3)
        for group in groups.values():
            passenger = v.totals(group)["passenger"]
            self.assertEqual(v.field.decision(passenger), "insufficient evidence")
            self.assertEqual(v.field.ratio(0, 0), "undefined")

    def test_eligibility_requires_fresh_direct_outage_and_no_exposure(self):
        direct = dict(src="direct", group="operator-outage", review=[])
        self.assertEqual(v.cohort("operators", direct, "sample"), "primary")
        self.assertNotEqual(v.cohort("transfer", direct, "retest"), "primary")
        for exclusion in [dict(src="indexed"), dict(review=["prior host"]), dict(group="station-status"),
                          dict(group="operator-guide"), dict(group="municipal-operator-outage")]:
            self.assertNotEqual(v.cohort("scope", direct | exclusion, "diagnostic"), "primary")

    def test_same_id_on_different_passages_is_not_recovered_recall(self):
        # The same number changes stations. Total recall and precision would mask it.
        old = item("a", ["8"], ["8"], [])
        new = item("b", ["8"], [], ["8"], "other")
        c = v.totals([old, new])["passenger"]
        self.assertEqual((c["before_correct"], c["current_correct"], c["lost"], c["gained"]), (1, 1, 1, 1))
        self.assertEqual(v.field.decision(c), "miss")

    def test_template_counts_once_per_operator_and_omissions_are_independent(self):
        a = item("a", ["8"], [], ["8"])
        b, c = replace(a, digest="b"), replace(a, digest="c", operator="other")
        groups = v.checks([a, b, c, replace(c, digest="d", group="Boston")])
        self.assertEqual(groups["first per operator/template"], [a, c])
        self.assertEqual(groups["omit agency"], [c])
        self.assertEqual(groups["omit other"], [a, b])
        with self.assertRaises(ValueError):
            v.totals([a, a])

    def test_one_extra_prediction_at_the_boundary(self):
        truth = list(map(str, range(1, 20)))
        for extra, decision in [(["55"], "meets sample target"), (["55", "56"], "miss")]:
            stats = v.totals([item("a", truth, truth, truth + extra)])["passenger"]
            self.assertEqual(v.field.decision(stats), decision)

    def test_known_notice_and_structured_feed_have_different_failure_modes(self):
        cases = v.entries()
        for name, count, passenger, missed in [("Genoa sections", 3, 2, 3), ("Buenos Aires station boards", 13, 0, 17)]:
            stats = v.totals([r for r in cases if r.group == name])
            self.assertEqual(stats["passenger"]["n"], count)
            for version in ("before", "current"):
                self.assertEqual(stats["passenger"][version + "_correct"], passenger)
                self.assertEqual(stats["passenger"][version + "_extra"], 0)
                self.assertEqual(stats["affected"][version + "_missed"], missed)
        self.assertEqual(sum(v.totals([r])["passenger"]["lost"] for r in cases), 0)

    def test_full_article_does_not_count_as_two_new_events(self):
        data = json.loads(v.scope.RESULTS.read_bytes())
        cases = json.loads(v.scope.LABELS.read_bytes())
        parts = v.scope.verify(cases, data)
        self.assertNotIn(v.scope.FULL, v.panel.catalog())
        for version in ("before", "current"):
            entire = data["article"]["readings"][version]
            self.assertEqual(entire["passenger"], ["1", "2"])
            self.assertEqual(entire["affected"], [])
            for k, expected in enumerate([["2"], ["1"], []], 1):
                self.assertEqual(parts[f"sarzano-{k}"]["readings"][version]["passenger"], expected)
        parts.pop("sarzano-3")
        with self.assertRaises(ValueError):
            v.scope.verify(cases, data)

    def test_station_block_keeps_working_neighbor_and_rejects_missing_state(self):
        a = dict(descripcion="Ascensor N°1", funcionando=False)
        b = dict(descripcion="Ascensor N°2", funcionando=True)
        station = dict(idEstacion=17, accesos=[a, b])
        feed = [dict(estaciones=[station, dict(idEstacion=18, accesos=[b])])]
        self.assertEqual(list(v.scope.boards(feed)),
                         [("ba-17", "Ascensor N°1 Estado: Detenido\nAscensor N°2 Estado: Funcionando")])
        a["funcionando"] = None
        with self.assertRaises(ValueError):
            list(v.scope.boards(feed))

    def test_model_fingerprint_handles_crlf_but_changes_with_nested_assets(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "assistance_review.py").write_bytes(b"import reader\n")
            (root / "reader.py").write_bytes(b"file = 'weights.json'\n")
            (root / "data").mkdir()
            asset = root / "data" / "weights.json"
            asset.write_bytes(b"{}\n")
            stamp = v.reader_digest(root)
            asset.write_bytes(b"{}\r\n")
            self.assertEqual(v.reader_digest(root), stamp)
            asset.write_bytes(b"[]\n")
            self.assertNotEqual(v.reader_digest(root), stamp)
