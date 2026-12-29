from unittest import TestCase
import unicodedata

from notice_demo import inspect,fixtures,prose_evidence
import prose_review as reader
from tools.paraphrases import drafts


def read(text):
    return reader.predict(text,reader.load())


class PassageTests(TestCase):
    def test_middle_dot_keeps_ids_and_source_positions(self):
        for ids in (("84","05"),("8","11","02"),("０４","９")):
            text="승강기 "+"·".join(ids)+"호기를 이용해 주세요."
            out=read(text)
            expected=[unicodedata.normalize("NFKC",i) for i in ids]
            self.assertCountEqual(out["model"],expected)
            for i,code in enumerate(expected):
                a,b=out["evidence"][code]
                self.assertEqual(text[a:b],ids[i])

    def test_separator_does_not_create_advice(self):
        for text in ("승강기 14·15호기를 이용하지 마세요.", "승강기 21·32호기 점검 중입니다.",
                     "출구 11·21호기를 이용해 주세요."):
            self.assertFalse(read(text)["model"])
        for text in ("Lift 9·3", "2·3층", "3·4호선", "4~6·7호기"):
            self.assertEqual(reader.view(text),text)

    def test_only_explicit_suspensions(self):
        for text in ("升降機", "26号电梯暂停使用？", "21号电梯未暂停使用。",
                     "26号电梯暂停使用 前，请改乘23号电梯。", "若21号电梯暂停使用，請另行安排。",
                     "승강기 14호기는 운행 중지 중이 아닙니다.", "승강기 14호기는 운행 중지 예정입니다."):
            self.assertEqual(read(text)["affected"],[],text)
        for text in ("14號電梯暫停使用。","14号电梯暂停使用。","승강기 14호기는 운행 중지 중입니다."):
            out=read(text)
            self.assertEqual([x["id"] for x in out["affected"]],["14"])
            self.assertFalse(out["model"])
            self.assertEqual(text[slice(*out["affected"][0]["span"])],"14")

    def test_chinese_swap_and_conflicting_recommendation(self):
        notice="27号电梯暂停使用。残障乘客请改乘28号电梯。"
        draft="28号电梯暂停使用。残障乘客请改乘27号电梯。"
        self.assertEqual(inspect(notice,draft)["prose"]["blocked"],["27"])
        self.assertEqual(inspect(notice,notice.replace("28","27"))["prose"]["disputed"],["27"])

    def test_work_list_ends_at_new_subject(self):
        notice=("Equipamentos em manutenção:\r\n  2.ª fase:\r\n  Elevador 09 – rua\r\n"
                "Elevador 7 - cais\nOutras informações\nElevador 6 – acesso")
        out=read(notice)
        self.assertEqual([notice[slice(*r["span"])] for r in out["maintenance"]],["09","7"])
        self.assertFalse(out["affected"] or out["model"])
        c=inspect(notice,"Use lift 09.")["prose"]
        self.assertEqual(c["contrary"],["09"])
        self.assertFalse(c["blocked"])


class FullDraftTests(TestCase):
    notice="Lift 02 is unavailable. Use lift 71."

    def test_control_edits_keep_numbers_and_other_clauses(self):
        source="Elevator 02 unavailable\nUse elevators 71 and 72. If unavailable, call 500."
        controls=dict(drafts(source))
        self.assertEqual(controls["both"],"lift 02 out of service\nUse lifts 71 and 72. If unavailable, call 500.")
        self.assertEqual(controls["status"].splitlines()[1],source.splitlines()[1])
        self.assertEqual(controls["lift"].count("unavailable"),2)
        with self.assertRaises(ValueError):
            list(drafts("Station unavailable\nTake the shuttle."))

    def test_control_summary_requires_the_same_notices_in_order(self):
        baseline={"edits":{"rows":[{"id":"a"},{"id":"b"}]}}
        with self.assertRaises(ValueError):
            prose_evidence(baseline,baseline,{"rows":[{"id":"b"},{"id":"a"}]})

    def check(self,draft,status):
        result=inspect(self.notice,draft)
        self.assertIsNone(result["comparison"])
        self.assertTrue(result["prose"]["hold"])
        self.assertEqual(result["prose"]["status"],status)
        return result["prose"]

    def test_swap_and_contradiction(self):
        c=self.check("Lift 71 is unavailable. Use lift 02.","hold")
        self.assertEqual((c["blocked"],c["reversed_status"]),(["02"],["71"]))
        c=self.check("Lift 02 is unavailable. Use lift 02.","hold")
        self.assertEqual(c["disputed"],["02"])
        self.assertFalse(c["changed_outage"])

    def test_distinguish_replacement_and_outage_edits(self):
        self.assertTrue(self.check("Lift 03 is unavailable. Use lift 71.","changed")["changed_outage"])
        self.assertFalse(self.check("Lift 02 is unavailable. Use lift 73.","changed")["changed_outage"])
        self.check("Lift 02 is unavailable. Take lift 71.","same")

    def test_missing_claim_or_warning_requires_a_person(self):
        for draft in ("Use lift 71.","Lift 02 is unavailable. Call staff.","Check the station map."):
            self.check(draft,"manual")
        self.assertEqual(inspect("Ask staff.","Ask staff.")["prose"]["status"],"manual")
        warning=self.notice+" Do not use lift 21."
        self.assertEqual(inspect(warning,self.notice)["prose"]["status"],"manual")
        self.assertEqual(self.check(warning,"manual")["changed_cautions"],["warnings"])
        self.assertEqual(inspect(warning,"Use lift 21.")["prose"]["contrary"],["21"])

    def test_separate_place_and_id_reads(self):
        out=inspect("Use lift 22 near exit 5.","Use lift 22 near exit 6.")
        self.assertEqual(out["comparison"]["missing"],["5"])
        self.assertEqual(out["prose"]["source"],["22"])
        self.assertTrue(out["prose"]["hold"])

    def test_replay_is_the_same_as_a_fresh_check(self):
        e=next(row for row in fixtures() if row["name"]=="Same numbers, wrong lift")
        self.assertIsNone(e["result"]["prose"])
        for sample in e["drafts"]:
            self.assertEqual(sample["reading"],inspect(e["text"],sample["text"]))
