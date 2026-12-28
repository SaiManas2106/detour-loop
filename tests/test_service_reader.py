import unittest

import service_reader as reader
from notice_demo import inspect
from tools import operator_gate, unnumbered


class ServiceReaderTests(unittest.TestCase):
    def test_work_scoped_to_its_subject_with_reversed_numbers(self):
        for a,b in (("3","7"),("7","3"),("14","65"),("65","14")):
            for join in (""," ","\n","　\r\n "):
                text=f"🚊 エレベーター（{a}号機）の{join}点検作業を行います。反対側のエレベーター（{b}号機）をご利用ください。"
                with self.subTest(a=a,b=b,join=join):
                    r=inspect(text,lift_ids=a)
                    self.assertEqual(r["maintenance"],[a])
                    self.assertEqual(r["suggested"],[b])
                    self.assertTrue(r["copied"]["hold"])
                    self.assertEqual(r["copied"]["missing"],[b])
                    self.assertFalse(inspect(text,lift_ids=b)["copied"]["hold"])
                    for mark in r["marks"]:
                        start,end=mark["span"]
                        self.assertEqual(text[start:end],mark["id"])

    def test_fullwidth_source_offsets_and_distinct_status(self):
        t="エレベーター（８号機）の\n部品交換工事を行います。エレベーター（５号機）をご利用ください。"
        r=inspect(t,lift_ids="8")
        self.assertEqual(r["affected"],[])
        self.assertEqual(r["maintenance"],["8"])
        self.assertEqual(r["suggested"],["5"])
        self.assertEqual([t[a:b] for a,b in (m["span"] for m in r["marks"])],["８","５"])

    def test_work_alone_has_no_replacement(self):
        t="エレベーター（8号機）の保守点検を行います。"
        r=inspect(t,lift_ids="8")
        self.assertEqual(r["suggested"],[])
        self.assertTrue(r["copied"]["hold"])
        self.assertEqual(r["copied"]["status"],"check")

    def test_no_join_across_other_clauses_or_paragraphs(self):
        for tail in ("\n\n更新工事を行います。","。点検作業を行います。","隣のエレベーター（9号機）の修理を行います。",
                     "交換工事後にご利用ください。","隣のエレベーターの点検作業を行います。"):
            with self.subTest(tail=tail):
                r=inspect("エレベーター（6号機）の"+tail)
                self.assertNotIn("6",r["maintenance"])

    def test_same_id_is_preserved_and_flagged(self):
        t="エレベーター（9号機）の交換工事を行います。\nエレベーター（9号機）をご利用ください。"
        r=inspect(t,lift_ids="9")
        self.assertEqual(r["suggested"],["9"])
        self.assertEqual(r["copied"]["status"],"same")
        self.assertTrue(r["copied"]["hold"])

    def test_instruction_line_is_never_an_id(self):
        for cmd in ("Prendre l’ascenseur vers le parc","À la station Centrale, reprendre l’ascenseur pour sortir",
                    "Emprunter un autre ascenseur vers le quai 8"):
            with self.subTest(cmd=cmd):
                t="15.  "+cmd+".\n"
                r=reader.predict(t,reader.load())
                self.assertEqual(r["model"],[])
                self.assertEqual([t[a:b] for a,b in r["description_spans"]],[cmd])

    def test_negation_outages_and_equipment_ids(self):
        for t in ("Ne pas prendre l’ascenseur.","Évitez de prendre l’ascenseur.",
                  "Prendre l'ascenseur est impossible.","Si possible, prendre l’ascenseur.",
                  "Prendre l'ascenseur en panne.","Prendre l'ascenseur 5."):
            with self.subTest(t=t):
                r=reader.predict(t,reader.load())
                self.assertEqual(r["description_spans"],[])
        self.assertEqual(r["model"],["5"])

    def test_exposures_stay_seen_under_aliases(self):
        history,_=unnumbered.audit()
        for alias in ("Keolis Rennes","SL","Ichinoya Parking"):
            self.assertIn(operator_gate.key(alias),history.operators)
