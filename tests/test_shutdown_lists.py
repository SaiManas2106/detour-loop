import unittest

import assistance_review as reader
import notice_demo
import shutdown_lists


class ShutdownLists(unittest.TestCase):
    def test_literal_units_across_wrapped_lines(self):
        for size in (2, 6, 12, 21):
            keys = [str(7 + i * 2) for i in range(size)]
            for separator in ("、", "・", ", "):
                rows = [separator.join(k + "号機" for k in keys[a:a+6]) for a in range(0, size, 6)]
                text = "🚇 エレベーター\n（１）休止日時\n午後９時\n（２）対象号機\n" + "\n".join(rows)
                result = reader.predict(text, reader.load())
                self.assertEqual({i["id"] for i in result["affected"]}, set(keys))
                for i in result["affected"]:
                    self.assertEqual(text[slice(*i["span"])], i["id"])
                self.assertFalse(result["model"])

    def test_mixed_subjects_and_retractions_do_not_bind(self):
        for prefix, body in [
            ("エレベーター", "対象号機\n３号機、５号機"),
            ("エレベーター休止日時", "発電機\n対象号機\n３号機、５号機"),
            ("エレベーター停止日時", "対象号機\n３号機～８号機"),
            ("エレベーター停止日時", "対象号機\n３号機を除く"),
            ("エレベーター停止日時", "対象号機\n２階・３階"),
            ("エレベーター停止日時", "対象号機\n３号機、５号機\n※点検は延期です。"),
            ("エレベーター運転停止しません", "対象号機\n３号機、５号機"),
            ("貨物用エレベーター停止期間", "対象号機\n６号機"),
            ("エレベーター停止期間", "対象号機\n\n３号機"),
            ("エレベーター停止期間", "対象号機\n稼働中\n３号機")]:
            with self.subTest(prefix=prefix, body=body):
                out = {"condition_spans": [], "affected": []}
                shutdown_lists.apply(prefix+"\n"+body, out, lambda d, k, p: d["affected"].append(k))
                self.assertEqual(out["affected"], [])

    def test_table_requires_one_period_per_unit_and_unavailability(self):
        front = "エレベーターの運行を停止します。\n０２号機 ４号機 | "
        tail = "\n該当のエレベーターは使用できません。"
        periods = "令和9年7月上旬～7月中旬 令和9年8月2日～4日"
        text = front + periods + tail
        out = notice_demo.inspect(text)
        self.assertEqual(set(out["affected"]), {"02", "4"})
        self.assertFalse(out["suggested"])
        for bad in [front+periods, front+periods+tail.replace("使用できません", "利用可能です"),
                    front+"8月2日～4日"+tail, front+"8月2日～4日 9月1日～5日 10月1日～3日"+tail]:
            d = {"condition_spans": [], "affected": []}
            shutdown_lists.apply(bad, d, lambda r, k, p: r["affected"].append(k))
            self.assertFalse(d["affected"])

    def test_escort_during_a_stop_does_not_authorise_a_staff_car(self):
        s = "エレベーター休止中は職員用エレベーターまたは階段にご案内いたします。"
        result = notice_demo.inspect(s)
        self.assertTrue(result["conditions"])
        self.assertFalse(result["suggested"])
        self.assertFalse(notice_demo.inspect(s.replace("いたします", "いたしません"))["conditions"])


class IndirectAccess(unittest.TestCase):
    def test_physical_barriers_and_actions(self):
        for s in ("Det finst inga trinnfri tilkomst.", "Salen har ingen trinnfri inngang.",
                  "Galleriet er ikke tilgjengelig for rullestolbrukere.",
                  "Ved innslipp prioriterer vi rullestolbrukere.",
                  "Rullestolens bredde kan ikke være over 85 cm.",
                  "Vi ber rullestolbrukere benytte østre inngang.",
                  "Vi tar manuelle rullestoler om bord, men ikke elektriske.",
                  "For rullestol må vi få beskjed på forhånd."):
            with self.subTest(s=s):
                d = reader.predict(s, reader.load())
                self.assertTrue(d["condition_spans"] and reader.compare(d, [])["hold"])
                self.assertFalse(d["model"])
                for hint in d.get("advice", []):
                    self.assertTrue(all(s[slice(*hint[k])] for k in ("audience", "action")))

    def test_unrelated_or_negated_actions(self):
        for s in ("Huset har trinnfri inngang og heis.",
                  "Vi anbefaler ikke rullestolbrukere å ta heisen.",
                  "Det er ikke sant at salen har ingen trinnfri inngang.",
                  "Ved innslipp prioriterer vi ansatte med rullestol.",
                  "Rullestolbrukere får plass. Vi anbefaler å ta heisen.",
                  "Rullestol er tilgjengelig. Bagasjen kan ikke være over 60 cm.",
                  "Er galleriet ikke tilgjengelig for rullestolbrukere?",
                  "Heis fra parkering. Vi prioriterer drift av heisen.",
                  "Rapporten viser at bygget mangler trinnfri adkomst."):
            with self.subTest(s=s):
                d = reader.predict(s, reader.load())
                self.assertEqual(d["condition_spans"], reader.predict_banks(s, reader.load())["condition_spans"])
