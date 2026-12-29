import unittest

from tools.operator_gate import History, audit, screen_batch


def sample(**changes):
    return {**dict(agency="New Agency",url="https://agency.example/report",group="operator-outage",
                   id="fresh",expected=["007"],sha256="0"*64,normalized="1"*64),**changes}


class ExposureGate(unittest.TestCase):
    def test_operator_identity_across_a_news_report_and_directory(self):
        old=History()
        result=old.screen(sample(agency="Reporter",operator="Delhi Metro Rail Corporation"))
        self.assertIn("prior operator or possible affiliate",result["review"])
        self.assertIn("verify issuing operator",result["review"])

    def test_template_order_does_not_change_eligibility(self):
        old=History()
        batch=[sample(),sample(id="second",sha256="3"*64,normalized="4"*64)]
        self.assertFalse(any(x["review"] for x in screen_batch(old,batch)))
        self.assertIn("prior host", old.screen(sample(agency="Another",url="https://alerts.agency.example/x"))["review"])
        self.assertIn("repeated passage",old.screen(sample(agency="Another",url="https://else.example"))["review"])

    def test_near_copy_and_missing_digest_cannot_count(self):
        rows=screen_batch(History(),[sample(),sample(sha256="2"*64),sample(normalized="")])
        self.assertIn("repeated passage",rows[1]["review"])
        self.assertIn("check normalized",rows[2]["review"])

    def test_self_match_is_not_a_repeat_but_later_cross_matches_are(self):
        batch = [sample(normalized="0"*64),
                 sample(id="copy", sha256="2"*64, normalized="0"*64),
                 sample(id="third", sha256="3"*64, normalized="2"*64)]
        first, second, third = screen_batch(History(), batch)
        self.assertEqual([], first["review"])
        self.assertEqual(["repeated passage"], second["review"])
        self.assertEqual(["repeated passage"], third["review"])

    def test_current_new_sources_are_not_direct_operator_positives(self):
        _,items=audit()
        self.assertEqual(len(items),12)
        self.assertTrue(all(r["review"] for r in items))
        self.assertEqual({r["id"] for r in items if "prior operator or possible affiliate" in r["review"]},
                         {"copy-03","after-05"})
