import unittest

import access_reader
from notice_demo import inspect,fixtures
import passenger_review as reader
from tools import feed_review, operator_gate, purpose_audit, read_outage, role_audit


class PurposeTests(unittest.TestCase):
    def predict(self,text):
        return reader.predict(text,reader.load())

    def test_purpose_follows_clause_and_retains_offsets(self):
        for x,y in (("308","56"),("56","308"),("07","81"),("81","07")):
            for wording in ("For deliveries only, use lift {}.", "Use elevator {} for moving cargo.",
                            "Please take lift {} to transport parcels.", "For freight, please use lift {}."):
                with self.subTest(x=x,y=y,wording=wording):
                    text="🚉 "+wording.format(x)+" Passengers may use lift "+y+"."
                    p=self.predict(text)
                    self.assertEqual(p["model"],[y])
                    self.assertEqual([m["id"] for m in p["goods"]],[x])
                    a,b=p["goods"][0]["span"]
                    self.assertEqual(text[a:b],x)
                    self.assertEqual(next(i["reason"] for i in p["excluded"] if i["id"]==x),"goods")
                    self.assertTrue(reader.compare(p,[x])["hold"])
                    self.assertFalse(reader.compare(p,[y])["hold"])

    def test_load_is_not_an_outage(self):
        p=inspect("Use lift 09 to transport parcels.",lift_ids="09")
        self.assertEqual(p["goods"],["09"])
        self.assertFalse(p["affected"])
        self.assertFalse(any(m["role"]=="location" for m in p["marks"]))
        self.assertEqual(p["copied"]["status"],"check")
        self.assertTrue(p["copied"]["hold"])

    def test_no_removal_of_passenger_mentions(self):
        for t in ("Passengers with goods may use lift 13.", "Use the freight elevator 13 for platform 2.",
                  "Moving goods? Use lift 13 for the train.", "Passengers may take lift 13. For deliveries only, use lift 13.",
                  "Use lift 13 for freight. Passengers should use lift 13."):
            with self.subTest(t=t):
                p=self.predict(t)
                self.assertEqual(p["model"],["13"])
                self.assertNotIn(p["evidence"]["13"],[m["span"] for m in p["goods"]])

    def test_negative_and_group(self):
        t="Please do not use lift 23 to move goods."
        self.assertEqual(self.predict(t)["warnings"],access_reader.predict(t,reader.load())["warnings"])
        self.assertFalse(self.predict(t)["goods"])
        t="For deliveries, please use lifts 21 and 02. Use lift 08 to reach platform 2."
        self.assertEqual(inspect(t)["goods"],["02","21"])
        self.assertEqual(read_outage.read(t,"copy")["recommended_ids"],["08"])
        feed=feed_review.review(dict(timestamp=0,sha256="test",total=1,unique=1,selected={"key":[t]}),reader)
        self.assertEqual(feed["compare_first"],1)

    def test_direction_order_and_ambiguity(self):
        a="Direzione Mare: usare l’ascensore 09 e poi prendere l’ascensore 80."
        b="Direzione Nord: usare l’ascensore 09 e poi prendere l’ascensore 22."
        t=a+"\n"+b
        for draft,status in ((b+"\n"+a,"same"),(t.upper(),"same"),(a,"manual"),
                             (b+"\n"+b,"manual"),("Nessuna indicazione.","manual"),
                             (t.replace("80","22").replace("Nord","Sud"),"manual"),
                             (t.replace("09","80",1),"different"),
                             (t.replace("09","X",1).replace("80","09",1).replace("X","80",1),"different")):
            with self.subTest(draft=draft):
                c=inspect(t,draft)["directions"]
                self.assertEqual(c["status"],status)
                self.assertTrue(c["hold"])
        self.assertEqual(inspect(a+"\n"+a,a)["directions"]["reason"],"ambiguous")

    def test_assistance_is_independent_of_order(self):
        example=next(e for e in fixtures() if e.get("drafts"))
        swapped,missing,corrected=[d["comparison"] for d in example["drafts"]]
        self.assertTrue(all(c["same_ids"] and c["hold"] for c in (swapped,missing,corrected)))
        self.assertEqual(swapped["status"],"different")
        self.assertEqual(missing["status"],"same")
        self.assertEqual(missing["unconfirmed_assistance"],["15","16"])
        self.assertFalse(corrected["unconfirmed_assistance"])
        self.assertEqual(corrected["status"],"same")

    def test_frozen_denominators(self):
        history,rows=purpose_audit.audit()
        for alias in ("Nankai Electric Railway","Keio Corporation","Taman Rasuna Apartment"):
            self.assertIn(operator_gate.key(alias),history.operators)
        raw=role_audit.read("direction-roles-first")
        after=role_audit.read("direction-roles-retest")
        for predictions,extras in ((raw,2),(after["passages"],0)):
            stats=purpose_audit.summary(rows,predictions)
            self.assertEqual(stats["rail"]["n"],6)
            self.assertIsNone(stats["rail"]["ids"]["precision"])
            self.assertIsNone(stats["rail"]["ids"]["recall"])
            self.assertEqual(stats["housing"]["ids"]["extra"],extras)
            self.assertEqual(stats["housing"]["ids"]["correct"],2)
        stats=purpose_audit.check_trial(after["drafts"])
        self.assertEqual((stats["drafts"],stats["identified"],stats["control_changes"]),(8,4,0))
        with self.assertRaises(ValueError):
            purpose_audit.check_trial(after["drafts"][:-1])
