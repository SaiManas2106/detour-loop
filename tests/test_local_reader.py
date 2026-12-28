import json
from unittest import TestCase
from unittest.mock import patch

import local_reader as local


class LocalReaderTests(TestCase):
    def response(self, ids):
        return dict(done=True, done_reason="stop", model=local.MODEL,
                    message=dict(content=json.dumps(dict(ids=ids))))

    def test_exact_codes_preserve_zeros(self):
        self.assertEqual(local.parse(self.response(["03", "03", "L4", "A"])), ["03", "A", "L4"])

    def test_malformed_is_not_a_valid_abstention(self):
        self.assertEqual(local.parse(self.response([])), [])
        for r in [self.response("02"), self.response([2]), self.response([""]),
                  dict(self.response([]), done_reason="length"), dict(self.response([]), model="other")]:
            with self.assertRaises(local.LocalError):
                local.parse(r)

    def test_id_not_found_in_passage_counts_against_model(self):
        r = local.compare("Take the lift to level 6.", ["6", "19"])
        self.assertEqual(r["model"], ["19", "6"])
        self.assertEqual(r["combined"], [])

    def test_prior_correct_link_cannot_be_removed(self):
        for ids in [[], ["301"], ["203", "204", "301"]]:
            r = local.compare("Use elevators 203 and 204 to reach exit 301.", ids)
            self.assertEqual(r["baseline"], ["203", "204"])
            self.assertEqual(r["combined"], ["203", "204"])

    def test_grounded_list_and_offsets(self):
        text = "Please use lifts A / D & H to reach the concourse."
        positions = local.supported(text)
        self.assertEqual(set(positions), {"A", "D", "H"})
        for key, (a, b) in positions.items():
            self.assertEqual(text[a:b], key)

    def test_guard_does_not_add_incidental_or_unavailable_ids(self):
        for t in ["Lift M has closed.", "Walk past lift M.", "Use the path near lift M.",
                  "Do not use lift M.", "Take lift M only after repairs are complete.",
                  "Take the lift 2 floors down.", "If lift M reopens, use lift M."]:
            self.assertFalse(local.supported(t), t)

    @patch("local_reader.http.client.HTTPConnection")
    def test_loopback_only_and_no_redirects(self, http):
        http.return_value.getresponse.return_value.status = 302
        with self.assertRaises(local.LocalError):
            local.infer("Take lift C.")
        http.assert_called_once_with("127.0.0.1", 23187, timeout=100)
        http.return_value.request.assert_called_once()
        with self.assertRaises(ValueError):
            local._api("/api/pull")
        with self.assertRaises(ValueError):
            local.infer("X" * 3001)

    @patch("local_reader._api")
    def test_model_digest_mismatch_aborts(self, api):
        api.return_value = {"models": [{"name": local.MODEL, "digest": "other"}]}
        with self.assertRaises(local.LocalError):
            local.identity()
