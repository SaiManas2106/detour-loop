import unittest

import access_reader as reader
from notice_demo import inspect
from tools import feed_review, metro_audit, operator_gate, read_outage


class AccessTests(unittest.TestCase):
    def predict(self,text):
        return reader.predict(text,reader.load())

    def test_orders_change_without_changing_the_set(self):
        for x,y in (("006","84"),("84","006"),("327","501"),("501","327")):
            for lead in ("Usare", "Prendere","Utilizzare"):
                t=f"🚇 Direzione Monte: {lead} l’ascensore {x} e poi l’ascensore {y} per il binario 2."
                with self.subTest(x=x,y=y,lead=lead):
                    out=self.predict(t)
                    self.assertEqual(out["model"],sorted([x,y]))
                    self.assertEqual(out["paths"],[dict(direction="Monte",ids=[x,y],span=[0,len(t)-1])])
                    for k,(a,b) in out["evidence"].items():
                        self.assertEqual(t[a:b],k)
                    self.assertTrue(reader.compare(out,[y,x])["hold"])

    def test_no_sequence_from_alternatives_or_lists(self):
        for t in ("Verso Nord: utilizzare l'ascensore 29 oppure l'ascensore 80.",
                  "Direzione Campo: prendere gli ascensori n. 29 e 80."):
            out=self.predict(t)
            self.assertEqual(out["model"],["29","80"])
            self.assertFalse(out["paths"])

    def test_unrelated_numbers_conditions_and_negation(self):
        cases=("L'ascensore n. 4 è fuori servizio.","Utilizzare l'ascensore al binario 3.",
               "È vietato utilizzare l’ascensore 15.","Si prega di non utilizzare l’ascensore n.1.",
               "Se l’ascensore 05 è fuori servizio, utilizzare l’ascensore 4.",
               "Ingresso tramite l’ascensore n.17 non disponibile.",
               "Ascensori 10, 11 e 12 in manutenzione.","L’ascensore n. 55 è di nuovo in servizio.",
               "Utilizzare l’ascensore adiacente. Telefono 010 123456.",
               "Per i binari 1 e 2 usare le scale mobili 4 e 5.")
        for t in cases:
            with self.subTest(t=t):
                self.assertEqual(self.predict(t)["model"],[])

    def test_malformed_and_non_unit_digits(self):
        for x in ("3-8","31/01/2027","02:45","8° piano","5 giugno","1a","12345678","22.9"):
            with self.subTest(x=x):
                self.assertFalse(self.predict("Utilizzare l'ascensore "+x+".")["model"])

    def test_declared_outage_not_a_suggestion(self):
        t="L’ascensore 017 è fuori servizio, usare l'ascensore n. 18 per il binario 20."
        result=inspect(t,lift_ids="017")
        self.assertEqual(result["affected"],["017"])
        self.assertEqual(result["suggested"],["18"])
        self.assertTrue(result["copied"]["hold"])

    def test_staff_instruction_binds_to_one_group(self):
        t=("Direzione Mare: usare l’ascensore 89 e poi prendere l’ascensore 06.\n"
           "L’ascensore 06 è utilizzabile solo con assistenza. Per usarlo contattare il personale.")
        result=inspect(t,lift_ids="89,06")
        self.assertEqual(result["assisted"],["06"])
        self.assertEqual(result["copied"]["status"],"same")
        self.assertTrue(result["copied"]["hold"])
        self.assertEqual(len(result["conditions"]),2)
        self.assertEqual(inspect(t.replace("Per usarlo","Per informazioni"))["assisted"],[])
        self.assertFalse(inspect(t.replace("L’ascensore 06","Il bagno"))["assisted"])

    def test_do_not_carry_assistance_across_another_sentence(self):
        t=("Usare l'ascensore 25. Ascensore 30 utilizzabile solo con assistenza. "
           "Ascensore 31. Per usarlo contattare il personale.")
        self.assertEqual(self.predict(t)["assisted"],[])

    def test_feed_and_cli_keep_review_context(self):
        t="Direzione Valle: prendere l'ascensore 11 e poi l'ascensore 18."
        item=feed_review.review(dict(timestamp=0,sha256="test",total=1,unique=1,selected={"key":[t]}),reader)
        self.assertEqual(item["compare_first"],1)
        out=read_outage.read(t,"copy")
        self.assertEqual(out["paths"][0]["ids"],["11","18"])
        self.assertIn("Hold",out["review"])
        for key in ("11","18"):
            self.assertIn([t.index(key),t.index(key)+2],out["source_spans"][key])

    def test_operator_and_template_accounting(self):
        history,rows=metro_audit.audit()
        self.assertIn(operator_gate.key("AMT Genoa"),history.operators)
        self.assertNotEqual(operator_gate.key("AMT Genova"),operator_gate.key("ATM"))
        first=metro_audit.summary(rows,metro_audit.role_audit.read("direction-metro-first"))
        self.assertEqual(first["direct"]["ids"]["missed"],12)
        self.assertIsNone(first["direct"]["ids"]["precision"])
        self.assertEqual(first["first"]["ids"]["missed"],6)
        self.assertEqual(first["other"]["n"],2)
