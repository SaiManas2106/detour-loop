import unittest
import unicodedata

import instruction_reader as reader


class Instructions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def check(self, text, expected):
        p = reader.predict(text,self.weights)
        self.assertEqual(p["model"],sorted(expected),text)
        for key in p["model"]:
            a,b = p["evidence"][key]
            self.assertEqual(key,unicodedata.normalize("NFKC",text[a:b]))
        return p

    def test_numeric_changes_and_role_reversals(self):
        for a,b in (("84","06"),("7","19"),("007","003")):
            for x,y in ((a,b),(b,a)):
                for preamble in ("交換工事中は", "点検期間中は", "作業中には"):
                    self.check(f"エレベーター（{x}号機）を休止。\n{preamble} {y}号機 をご利用ください。",[y])
                for relation in ("の隣の","裏側の","の手前の","の向かい側の"):
                    p=self.check(f"エレベーター（{x}号機）{relation}エレベーター（{y}号機）をご利用ください。",[y])
                    self.assertIn("landmark",[r["reason"] for r in p["excluded"]])

    def test_no_silent_range_or_list_tail(self):
        for join in ("〜","～","-","–","、","/"):
            self.check(f"エレベーターの点検中。工事期間中は 4{join}8号機をご利用ください。",[])
        self.check("エレベーターの点検中。９号機または７号機をご利用ください。",["7","9"])

    def test_negative_and_non_lift_context(self):
        self.check("エレベーターの工事中です。7号機を使用しないでください。",[])
        self.check("工事中は 4号機 をご利用ください。",[])
        for machine in ("エスカレーター","発電機","洗濯機","航空機"):
            self.check(f"エレベーターを点検します。{machine}の案内。\n4号機をご利用ください。",[])

    def test_explicit_and_location_roles(self):
        p=self.check("Lift 07 is closed. Use lift 03.",["03"])
        self.assertEqual([],p["track_leads"])
        for t in ("Lift 047 naar spoor 6/7. Je komt aan op spoor 6 / 7, waar je met de lift naar buiten kunt.",
                  "Elevator 047 for tracks 6/7 is open. Arrive at tracks 6/7 and use the lift."):
            p=self.check(t,[])
            lead,=p["track_leads"]
            self.assertEqual("047",t[slice(*lead["span"])])
            self.assertEqual("6/7",lead["track"])

    def test_no_ambiguous_platform_links_or_vetoes(self):
        anchor="Lift 21 naar spoor 8. "
        for t in ("Lift 22 naar spoor 8. Je komt aan op spoor 8, waar je met de lift vertrekt.",
                  "Je komt aan op spoor 8, waar je niet met de lift kunt vertrekken.",
                  "Je komt aan op spoor 18, waar je met de lift vertrekt.",
                  "Je komt aan op spoor 8/9, waar je met de lift vertrekt."):
            self.assertEqual([],reader.track_leads(anchor+t))
