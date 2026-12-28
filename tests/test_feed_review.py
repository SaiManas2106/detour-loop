import json
import unittest

import copy_reader
from tools import feed_audit, feed_review as feed, swap_audit


def entity(key,*texts):
    return {"id":key,"alert":{"descriptionText":{"translation":[
        {"text":t,"language":"es"} for t in texts]}}}


def batch(*entries):
    return {"header":{"timestamp":"16","gtfsRealtimeVersion":"2.0"},"entity":entries}


class ServiceFeeds(unittest.TestCase):
    def test_preserve_colliding_tags_and_ids(self):
        obj = batch(entity("abc","Ascensor de vía 1.","Ascensor de vía 2."),
                    entity("abc","Ascensor de vía 3."))
        at,items = feed.parse(obj)
        self.assertEqual((at,len(items),len(items["abc"])),(16,1,3))
        measured = feed.check(items["abc"],copy_reader,copy_reader.load())
        self.assertTrue(measured["scope_changed"])
        self.assertFalse(measured["recommendations_changed"])

    def test_same_numbers_but_different_roles(self):
        versions = ["Lift 16 to track 17.","Lift 17 to track 16."]
        result = feed.check(versions,copy_reader,copy_reader.load())
        self.assertTrue(result["scope_changed"])
        self.assertEqual(feed.scope("vías 1 y 2, línea 7"),feed.scope("Tracks 2 and 1"))
        self.assertEqual(feed.scope("Call 800 223 1221 by 12:31 on line 73"),[])

    def test_join_by_tag_never_by_position(self):
        a = dict(header_text=dict(translation=[dict(language="en",text="A"),dict(language="es",text="B")]),
                 description_text=dict(translation=[dict(language="es",text="1"),dict(language="en",text="2")]))
        self.assertEqual(list(feed.renderings(a)),["B\n1","A\n2"])

    def test_require_complete_input(self):
        obj = batch(entity("a","Lift 21."))
        obj["header"]["incrementality"]="DIFFERENTIAL"
        with self.assertRaises(ValueError):
            feed.parse(obj)
        with self.assertRaises(ValueError):
            feed.parse({"results":[],"meta":{"elevators_out":2}})
        with self.assertRaises(ValueError):
            feed.parse(batch({"id":"a","vehicle":{}}))

    def test_foreign_agencies_remain_exposed(self):
        prior,lock = feed_audit.audit()
        for name in ("Renfe Viajeros","SNCF Voyageurs","Southeastern Pennsylvania Transportation Authority",
                     "Calgary Transit","ETS","Bay Area Rapid Transit"):
            self.assertIn(feed_audit.operator_gate.key(name),prior.operators)
        result = json.loads(feed_audit.FIRST.read_bytes())
        scores = feed_audit.summary(lock,result)
        self.assertEqual(scores["groups"]["outages"]["n"],42)
        self.assertIsNone(scores["groups"]["all"]["recommended_union"]["precision"])
        self.assertEqual(scores["decisions"]["scope"],dict(n=17,caught=1,missed=0,unnecessary=0))
        result["items"][0]["versions"][0]["sha256"]="wrong"
        with self.assertRaises(ValueError):
            feed_audit.summary(lock,result)

    def test_source_can_name_the_same_id_twice(self):
        self.assertFalse(list(swap_audit.drafts(dict(expected=["07"],affected="07"))))
        self.assertEqual(list(swap_audit.drafts(dict(expected=["08","02"],affected="07"))),
                         [(False,["08","02"]),(True,["07","02"])])

    def test_first_errors_are_retained(self):
        labels=json.loads((swap_audit.DATA/"swap-labels.json").read_bytes())
        result=swap_audit.summary(labels,json.loads(swap_audit.FIRST.read_bytes()))
        for key in ("all","strict"):
            stats=result[key]["copy"]
            self.assertEqual((stats["correct"],stats["extra"],stats["missed"]),(14,1,1))
        self.assertEqual(result["all"]["editorial"]["copy"]["missed"],1)
