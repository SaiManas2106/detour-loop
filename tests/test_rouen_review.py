from collections import Counter
import json
from unittest import TestCase
from unittest.mock import patch

from tools import rouen_review as study, shift_feeds as feeds


class FeedTest(TestCase):
    def test_complete_locked_selection(self):
        census = json.loads(feeds.INDEX.read_bytes())
        self.assertEqual(census["catalog"], [8206, 548, 153])
        rows = census["feeds"]
        self.assertEqual(tuple(r["id"] for r in rows), feeds.IDS)
        self.assertEqual([sum(r[k] for r in rows) for k in ("entities", "alerts", "distinct_texts")],
                         [2692, 647, 435])
        found = Counter(k.split(":")[-1] for r in rows for k in r["candidates"])
        self.assertEqual(found.pop("674"), 1)
        self.assertEqual(found, {r["event"]: 2 for r in study.locked()})

    def test_mixed_feeds_and_translations(self):
        def entity(key, words, effect="OTHER_EFFECT"):
            return dict(id=key, alert=dict(effect=effect, descriptionText=dict(
                translation=[dict(language=lang, text=text) for lang, text in words])))
        obj = dict(header=dict(timestamp="1234", gtfsRealtimeVersion="2.0"), entity=[
            dict(id="vehicle", vehicle={}),
            entity("a", [("en", "Station 8"), ("pl", "Awaria windy")]),
            entity("b", [("fr", "Travaux")], "ACCESSIBILITY_ISSUE"),
            entity("c", [("en", "Platform 2")])])
        with patch.object(feeds.feed, "decode", return_value=obj):
            row, found = feeds.screen("test", b"sample")
            self.assertEqual((row["entities"], row["alerts"], row["distinct_texts"]), (4, 3, 4))
            self.assertEqual(found, {"a": ["Station 8", "Awaria windy"], "b": ["Travaux"]})
            obj["entity"].append(obj["entity"][1])
            with self.assertRaises(ValueError):
                feeds.screen("test", b"sample")

    def test_plain_body_and_unrelated_metadata(self):
        self.assertEqual(feeds.passage("Titre\n<p>Rue&nbsp;A</p><p>B &amp; C</p>"), "Titre\nRue A B & C")
        data = [dict(id="r", headerText="Info", descriptionText="Route 2", effect="DETOUR",
                     unrelated="Elevator 73")]
        row, selected = feeds.screen("mdb-1428", json.dumps(data).encode())
        self.assertEqual((row["alerts"], selected), (1, {}))


class RouenTest(TestCase):
    def test_frozen_operator_split_including_every_omission(self):
        nv = study.nv
        rows = study.extend(study.previous.extend(nv.entries()))
        groups = nv.checks(rows)
        self.assertEqual((len(rows), len(groups["all eligible"]), len(groups["first per operator/template"])),
                         (211, 12, 9))
        self.assertEqual(sum(name.startswith("omit ") for name in groups), 6)
        owner = nv.field.gate.key(study.locked()[0]["agency"])
        self.assertEqual(len(groups["omit " + owner]), 8)
        self.assertEqual(len(groups[owner]), 4)
        counts = nv.totals(groups[owner])["affected"]
        self.assertEqual((counts["before_missed"], counts["current_missed"]), (3, 3))
        for sample in groups.values():
            report = nv.totals(sample)["passenger"]
            self.assertEqual((report["current_extra"], report["lost"]), (0, 0))
            self.assertEqual(nv.field.decision(report), "insufficient evidence")

    def test_readings_cannot_be_cherry_picked_or_duplicated(self):
        with self.assertRaises(ValueError):
            study.extend(study.extend([]))
        packet = json.loads(study.READINGS.read_bytes())
        packet.pop(next(iter(packet)))
        with self.assertRaises(ValueError):
            study.extend([], packet)
