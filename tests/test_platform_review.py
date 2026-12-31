from copy import deepcopy
from unittest import TestCase

from tools import platform_review as study


class PlatformTests(TestCase):
    def test_only_the_station_restriction_extends_the_panel(self):
        a = study.previous
        prior = a.extend(a.rouen.extend(a.shuttle.extend(study.nv.entries())))
        panel = study.extend(prior)
        groups = study.nv.checks(panel)
        self.assertEqual((len(panel), len(groups["all eligible"]),
                          len(groups["first per operator/template"])), (213, 14, 11))
        self.assertEqual(sum(name.startswith("omit ") for name in groups), 8)
        self.assertEqual(groups["omit echigotokimekirailway"], study.nv.checks(prior)["all eligible"])
        self.assertEqual(groups["echigotokimekirailway"], [panel[-1]])
        for rows in groups.values():
            stats = study.nv.totals(rows)["passenger"]
            self.assertEqual(study.nv.field.decision(stats), "insufficient evidence")
            self.assertEqual((stats["current_extra"], stats["lost"]), (0, 0))

    def test_a_missing_staff_cue_is_distinct_from_a_clean_id_result(self):
        staff = study.locked()[0]["staff"]
        packet = study.saved()
        self.assertEqual({k: r["length"] for k, r in packet.items()},
                         {"naoetsu": 144, "toyama": 185, "parking": 321, "toyama-flat": 247})
        for row in packet.values():
            for out in row["readings"].values():
                self.assertEqual(out, dict(passenger=[], affected=[], highlights=[], places=[], conditions=[]))
        for out in packet["naoetsu"]["readings"].values():
            self.assertEqual(study.coverage(staff, out["conditions"]), [False, False])
        self.assertEqual(study.coverage(staff, [[0, 112], [130, 143]]), [False, True])
        self.assertEqual(study.coverage(staff, [[107, 144]]), [True, True])

    def test_struck_words_and_controls_cannot_be_substituted(self):
        page = ('<h2 class="title">復旧</h2><div class="postbody">完了<br />'
                '<del>旧</del> &amp; <del>旧</del></div></article>unrelated')
        self.assertEqual(study.passage("toyama", page), "復旧\n完了\n&")
        self.assertEqual(study.passage("toyama", page, True), "復旧\n完了\n旧 & 旧")
        with self.assertRaises(ValueError):
            study.passage("toyama", page.replace("<del>", ""))
        packet = study.saved()
        for key in packet:
            bad = deepcopy(packet)
            bad[key]["digest"] = "0" * 64
            with self.assertRaises(ValueError):
                study.extend([], bad)
            bad.pop(key)
            with self.assertRaises(ValueError):
                study.extend([], bad)
        packet["naoetsu"]["readings"]["current"]["conditions"] = [[13, 145]]
        with self.assertRaises(ValueError):
            study.extend([], packet)
        with self.assertRaises(ValueError):
            study.extend(study.extend([]))
