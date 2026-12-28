from unittest import TestCase

import location_reader as reader
from tools import role_audit
from tools.read_outage import read


class LocationTests(TestCase):
    def parse(self,text):
        return reader.predict(text,role_audit.WEIGHTS)

    def test_abbreviated_units_require_both_elevator_and_instruction(self):
        for intro in ("空調機工事。", "エスカレーター点検。", ""):
            d = self.parse(intro+"B-23号機、C8、C9号機をご利用ください。")
            self.assertEqual(d["model"],[])
        for tail in ("運転停止。","を使用しないでください。","は工事中。","を除くすべてをご利用ください。"):
            self.assertEqual(self.parse("エレベーター交換。B-23号機"+tail)["model"],[])

    def test_group_source_spans_and_hyphens(self):
        for ids in (("T-85","K1","K2"),("W-45","AD2","BA8")):
            notice = "エレベーター工事。奥の {} 号機、左の {}、{} 号機をご利用ください。".format(*ids)
            z = read(notice,"location")
            self.assertEqual(set(z["source_forms"].values()),set(ids))
            self.assertEqual(len(z["recommended_ids"]),3)
            self.assertTrue(all(z["source_forms"][k] in notice for k in z["recommended_ids"]))

    def test_sides_sharing_digits(self):
        for a,b in (("北","南"),("西","東")):
            t = f"{a}７エレベーターは使用停止。{b}７エレベーターをご利用ください。"
            z = read(t,"location")
            self.assertEqual(z["recommended_ids"], [])
            point, = z["places"]
            self.assertEqual(point["key"],b+"7")
            self.assertEqual(t[slice(*point["span"])],b+"７")

    def test_equipment_is_still_equipment(self):
        d = self.parse("北口のエレベーター９号機をご利用ください。")
        self.assertEqual(d["model"],["9"])
        self.assertFalse(d["places"])

    def test_no_invented_access_points(self):
        for text in ("Use the lift at exit 7 instead of exit 9.", "Avoid lifts near exit 9.",
                     "The elevator at exit 2 is unavailable.", "Take bus 22 from exit 7.",
                     "西口エレベーターは使用禁止です。", "１番出入口付近のエレベーターは使用不可。"):
            self.assertFalse(self.parse(text)["places"],text)

    def test_bilingual_omissions_and_insertions(self):
        original = self.parse("５番か７番出入り口付近のエレベーターのご利用を。")
        for draft,missing,extra in (("Use lifts at exits 7 or 5.",[],[]),
                                     ("Use the lift at exit 5.",["7"],[]),
                                     ("Use lifts at exits 7 and 3.",["5"],["3"])):
            result = reader.compare_exits(original,self.parse(draft))
            self.assertEqual(result["missing"],missing)
            self.assertEqual(result["extra"],extra)
            self.assertEqual(result["status"],"check" if missing or extra else "same")

    def test_undetermined_source_never_clears(self):
        empty = self.parse("Check the station directory.")
        self.assertEqual(reader.compare_exits(empty,empty)["status"],"manual")

    def test_no_cross_operator_or_normalized_repeat(self):
        def row(name,url,text):
            return dict(id="sample",text=text,agency=name,url="https://"+url)
        old = row("A","x.org","Lift ３")
        for fresh in (row("A","y.org","notice"),row("B","x.org","different"),row("B","y.org","lift 3.")):
            with self.assertRaises(ValueError):
                role_audit.held_apart([old],[fresh])

    def test_duplicate_templates_count_once(self):
        labels = role_audit.read("location-probe")
        rows = role_audit.read("role-results")["location-probe"]["rows"]
        stats = role_audit.summarize(labels,rows,role_audit.VERSIONS)
        self.assertEqual(stats["operators"]["n"],6)
        self.assertEqual(stats["distinct_templates"]["n"],4)
