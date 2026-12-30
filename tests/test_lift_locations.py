import unittest

import assistance_review as reader
import lift_locations
from notice_demo import inspect
from tools import where_lift, wayfinding_check


class LocationEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights = reader.load()

    def compare_versions(self, text):
        before = reader.predict_rotation(text, self.weights)
        current = reader.predict(text, self.weights)
        for key in ("access_points", "description_spans"):
            self.assertTrue(all(v in current.get(key, []) for v in before.get(key, [])), key)
        for key in set(before) | set(current):
            if key not in ("access_points", "description_spans"):
                self.assertEqual(before.get(key), current.get(key), key)
        return current

    def test_exact_unicode_source_spans_and_onward_destination(self):
        for text, place in (
            ("♿ 下一班車：請改搭對側的電梯前往３號月台。", "對側"),
            ("服务调整，东侧电梯停用，请使用西侧电梯。", "西侧"),
            ("改札口の反対側のエレベーターをご利用ください。", "改札口の反対側"),
            ("外来棟北側のエレベーターをご利用下さい。", "外来棟北側"),
            ("Passagerer bedes benytte andre ruter. Brug elevatoren ved spor 82.", "spor 82"),
            ("Use the lift across from the ticket machines to reach platform 8.", "across from the ticket machines"),
        ):
            with self.subTest(text=text):
                row = self.compare_versions(text)
                self.assertEqual([place], where_lift.locations(text, row))
                self.assertFalse(row["model"])
                self.assertTrue(any(place in text[a:b] for a, b in row["description_spans"]))

    def test_the_new_supplement_never_uses_a_mention_alone(self):
        negatives = (
            "Do not use the lift by the library.", "Can I take the lift beside the stairs?",
            "If you use the lift next to the library, call first.", "The lift next to the library is closed.",
            "Staff only\nUse the elevator next to the library.", "Use the lift by the library for deliveries.",
            "Use the lift to reach the station.", "Take the lift at exit 9 or 10.", "Use lift 4 at the west entrance.",
            "東口エレベーターは点検中です。", "職員専用。南口のエレベーターをご利用ください。",
            "請勿使用北側電梯。", "請改用北側電梯（２號）。", "請使用３號電梯。", "請使用東側電扶梯。",
            "南側電梯故障，請勿使用北側電梯。", "员工请使用南侧电梯。", "Använd inte hissen vid norra ingången.",
            "Ikke benytt heisen på motsatt side.", "Nutzen Sie nicht den Aufzug am Nordausgang.",
            "Ne pas utiliser l’ascenseur côté rue.", "No utilice el ascensor junto a la entrada norte.",
        )
        for text in negatives:
            with self.subTest(text=text):
                self.assertEqual([], list(lift_locations.find(text)))
                self.compare_versions(text)

    def test_direction_structure_and_street_transfer_in_other_constructions(self):
        for text, place, replacement in (
            ("Take the inbound lift to the north exit.", "inbound", "outbound"),
            ("Please use the accessible southbound elevator.", "southbound", "northbound"),
            ("駅前では、中央連絡橋のエレベータを使用してください。", "中央連絡橋", "西連絡橋"),
            ("東ターミナル内のエレベーターをご利用ください。", "東ターミナル", "北ターミナル"),
            ("Benutzen Sie bitte den Lift am Konzertplatz.", "Konzertplatz", "Bahnhofsplatz"),
            ("Nehmen Sie den Aufzug und die Treppe in der Rosenallee.", "Rosenallee", "Gartenallee"),
        ):
            with self.subTest(text=text):
                row = self.compare_versions(text)
                self.assertIn(place, where_lift.locations(text, row))
                changed = text.replace(place, replacement)
                outcome = reader.compare_draft(text, changed, row, self.compare_versions(changed))
                self.assertTrue(outcome["hold"])
                self.assertNotEqual(outcome["places"]["source"], outcome["places"]["draft"])

    def test_named_places_cannot_override_restrictions_or_equipment_labels(self):
        for text in ("Do not take the outbound elevator.", "Use the inbound lift 4.",
                     "Use the city-bound lift for deliveries.", "Please use the eastbound train.",
                     "Use the street to reach the outbound lift.", "Staff only\nTake the inbound lift.",
                     "Benutzen Sie den Aufzug am Bahnhofplatz nicht.", "Der Lift am Torplatz ist kaputt.",
                     "専用連絡橋のエレベーターをご利用ください。", "地下道のエレベーターをご利用くださいませんか？"):
            self.assertEqual([], list(lift_locations.find(text, lift_locations.NAMED)), text)

    def test_scoring_requires_the_exact_occurrence_in_an_instruction(self):
        row = dict(unnumbered=True, expected=[], affected=["4"], place=[26, 34])
        out = dict(passenger=[], affected=[], highlights=[[0, 15]], places=[[26, 34]])
        counts = wayfinding_check.counts(row, out)
        self.assertEqual((0, 1, 1), (counts["exact"], counts["highlight"], counts["affected_missed"]))
        out["highlights"] = [[21, 37]]
        self.assertEqual(1, wayfinding_check.counts(row, out)["exact"])
        out["places"] = [[26, 33]]
        self.assertEqual(0, wayfinding_check.counts(row, out)["exact"])
        self.assertEqual(1, wayfinding_check.counts(dict(row, unnumbered=False), out)["extra_prompt"])

    def test_partial_archive_reuse_in_either_direction_stays_out(self):
        examples = [("small", "Take LIFT 27."), ("bigger", "請改用北側的電梯。下樓。"),
                    ("fresh", "Take the lift to the river."), ("copied", "Lift to the river.")]
        matches = wayfinding_check.overlap(examples, ["Caution! Take lift ２７. To exit.", "北側的電梯"])
        self.assertEqual({"small", "bigger", "copied"}, set(matches))

    def test_matched_ids_and_a_landmark_keep_prior_decision_without_approval(self):
        source = "Elevator 83 unavailable. Use elevator 47. Then use the lift near the stairs."
        for draft in (source, source.replace("Elevator", "Lift").replace("unavailable", "out of service")):
            result = inspect(source, draft)["prose"]
            self.assertEqual(["47"], result["source"])
            self.assertEqual("same", result["status"])
            self.assertEqual(["stairs"], result["places"]["source"])
            self.assertTrue(result["hold"])
        for draft in (source.replace("stairs", "information desk"), source.replace(" near the stairs", ""),
                      source.replace("Then", "Before boarding,")):
            self.assertNotEqual("same", inspect(source, draft)["prose"]["status"])
        unnamed = "Use the lift by the information desk."
        self.assertEqual("manual", inspect(unnamed, unnamed)["prose"]["status"])

    def test_location_does_not_invent_a_number_or_erase_a_prior_warning(self):
        for t in ("Lift 64 is unavailable. Use the other lift next to the library.",
                  "Use elevator 42. Do not use lift 45. Use the lift beside the ticket office.",
                  "請改用３號出口旁的電梯。", "Use the lift by the east entrance. Take lift 08."):
            with self.subTest(text=t):
                self.compare_versions(t)
        self.assertIn("64", inspect("Lift 64 is unavailable. Use the lift next to the library.",
                                   "Use lift 64.")["prose"]["blocked"])

    def test_two_instructions_and_staff_heading_reset(self):
        t = "Staff only\nPlease use the lift beside the library.\nPassengers\n請改用北側電梯。請使用服務台旁的電梯。"
        self.assertEqual(["北側", "服務台旁"], [t[slice(*r["place"])] for r in lift_locations.find(t)])

    def test_location_normalization_keeps_different_relations(self):
        t = "Use the lift across from the ticket machines."
        changed = t.replace("across from", "next to")
        row = inspect(t, changed)["prose"]
        self.assertEqual("changed", row["status"])
        self.assertNotEqual(row["places"]["source"], row["places"]["draft"])
        t = "請使用２號出口旁的電梯。"
        row = inspect(t, t.replace("２", "2"))["prose"]
        self.assertEqual(row["places"]["source"], row["places"]["draft"])
        self.assertTrue(row["hold"])

    def test_all_examples_use_the_real_editor_and_retain_manual_review(self):
        data = where_lift.demo()
        n = len(where_lift.CASES)
        self.assertEqual(dict(cases=n, changed=n, omitted=n, same=n, false_change=0),
                         data["summary"]["now"])
        for case in data["examples"]:
            for edit, draft in case["drafts"].items():
                with self.subTest(case=case["text"], edit=edit):
                    check = inspect(case["text"], draft["text"])["prose"]
                    self.assertTrue(check["hold"] and draft["hold"])
                    self.assertEqual(check["status"], draft["status"])
                    self.assertEqual(check["places"]["source_print"], case["locations"])
                    self.assertEqual(check["places"]["draft_print"], draft["places"])
                    self.assertEqual(dict(move="different", omit="missing", keep="same")[edit], draft["kind"])
