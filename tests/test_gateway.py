"""Offline contract checks only. The private CLI separately exercises a real Sprite."""

import contextlib
from io import StringIO
import json
import os
import unittest
from unittest.mock import patch

import pinecone_gateway as gateway


class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"DETOUR_PINECONE": "hybrid"}))
        self.discovery = self.enterContext(patch("pinecone_gateway.subprocess.run"))
        self.url = "http://sprite.internal/v1/gateway/pinecone/conn_example"
        self.discovery.return_value.stdout = self.discovery_response()
        self.http = self.enterContext(patch("pinecone_gateway.http.client.HTTPConnection"))
        self.client = self.http.return_value
        self.response = self.client.getresponse.return_value
        self.response.status = 200
        self.rows = [
            {"id": "m1", "station": "maverick", "text": "Lewis Courtyard entrance."},
            {"id": "a1", "station": "assembly", "text": "Assembly exit."},
        ]
        self.file = self.enterContext(patch("pinecone_gateway.BULLETINS"))
        self.file.read_text.return_value = json.dumps(self.rows)
        self.source = gateway._corpus()[1]
        self.index = {
            "name": gateway.INDEX, "deployment": gateway.DEPLOYMENT, "status": {"ready": True},
            "read_capacity": {"mode": "OnDemand"},
            "schema": {"fields": {"text": {
                "type": "string", "full_text_search": {}, "embed": {"model": gateway.MODEL},
            }}},
        }

    def discovery_response(self, url=None, status="connected", candidates=None):
        return json.dumps({"match": status, "connector": {"gateway_base_url": url or self.url},
                           "candidates": candidates})

    def hit(self, i=0, **changes):
        draft = self.rows[i]
        return {"_id": draft["id"], "source": self.source, "text": draft["text"],
                "station": draft["station"], "_score": 0.016,
                "_clauses": [None, {"rank": 1, "score": 0.9}], **changes}

    def respond(self, *values):
        self.response.read.side_effect = [json.dumps(v).encode() for v in values]

    def test_unset_mode_never_accesses_network_or_cli(self):
        del os.environ["DETOUR_PINECONE"]
        self.assertFalse(gateway.is_configured())
        with self.assertRaises(gateway.GatewayError):
            gateway.search("Lewis", "maverick")
        self.http.assert_not_called()
        self.discovery.assert_not_called()

    def test_discovery_rejects_missing_ambiguous_and_external_destinations(self):
        for reply in [
            self.discovery_response(status="available"),
            self.discovery_response(candidates=[{}, {}]),
            self.discovery_response(url="http://sprite.internal.example/v1/gateway/pinecone/name"),
            self.discovery_response(url=self.url + "/../other"),
            self.discovery_response(url=self.url + "?token=redacted"),
            self.discovery_response(url=self.url.replace("pinecone", "box")),
            "invalid response",
        ]:
            self.discovery.return_value.stdout = reply
            self.assertFalse(gateway.is_configured())
        self.discovery.side_effect = FileNotFoundError()
        self.assertFalse(gateway.is_configured())
        self.http.assert_not_called()

    def test_hybrid_search_filters_and_ranks_credential_free(self):
        self.respond({"matches": [self.hit()], "namespace": "bulletins"})
        self.assertTrue(gateway.is_configured())
        hits = gateway.search("Lewis", "maverick", 5)
        self.assertEqual(hits, [{"id": "m1", "score": 0.016,
                                "ranks": {"bm25": None, "semantic": 1}}])
        self.http.assert_called_once_with("sprite.internal", timeout=8)
        method, path, body, headers = self.client.request.call_args.args
        self.assertEqual(method, "POST")
        self.assertEqual(path, "/v1/gateway/pinecone/conn_example/indexes/"
                         "detour-loop-bulletins-v1/namespaces/bulletins/documents/search")
        self.assertEqual(headers, {"Content-Type": "application/json",
                                   "X-Pinecone-Api-Version": "2026-10"})
        payload = json.loads(body)
        self.assertEqual(payload["filter"], {"station": {"$eq": "maverick"},
                                              "source": {"$eq": self.source}})
        self.assertEqual(payload["top_k"], 5)
        self.assertEqual([x["type"] for x in payload["score_by"]], ["text", "embed"])
        self.assertTrue(payload["fusion"]["include_scores"])
        self.client.close.assert_called_once()

    def test_bm25_only_and_valid_empty_results(self):
        os.environ["DETOUR_PINECONE"] = "bm25"
        self.respond({"matches": [self.hit()]}, {"matches": []})
        self.assertEqual(gateway.search("Lewis", "maverick"), [{"id": "m1", "score": 0.016}])
        payload = json.loads(self.client.request.call_args.args[2])
        self.assertNotIn("fusion", payload)
        self.assertEqual(len(payload["score_by"]), 1)
        self.assertEqual(gateway.search("unmatched", "maverick"), [])

    def test_bm25_setup_never_enables_or_seeds_embeddings(self):
        os.environ["DETOUR_PINECONE"] = "bm25"
        self.respond({"indexes": []}, {}, self.index)
        gateway._create()
        payload = json.loads(self.client.request.call_args.args[2])
        self.assertNotIn("embed", payload["schema"]["fields"]["text"])
        with self.assertRaises(gateway.GatewayError):
            gateway._seed()

    def test_wonderland_drafts_undergo_same_source_check(self):
        row = dict(self.rows[0], station="wonderland", id="w01")
        self.file.read_text.return_value = json.dumps([row])
        tag = gateway._corpus()[1]
        self.assertNotEqual(tag, self.source)
        self.respond({"matches": [self.hit(_id="w01", station="wonderland", source=tag)]})
        self.assertEqual(gateway.search("lift", "wonderland")[0]["id"], "w01")

    def test_rejects_mixed_stale_or_malformed_matches(self):
        for result in [
            {}, {"matches": [self.hit()], "namespace": "other"},
            {"matches": [self.hit(1)]}, {"matches": [self.hit(_id="unseen")]},
            {"matches": [self.hit(source="previous-revision")]},
            {"matches": [self.hit(text="changed")]}, {"matches": [self.hit(), self.hit()]},
            {"matches": [self.hit(_score=float("nan"))]}, {"matches": [self.hit(_clauses=None)]},
            {"matches": [self.hit(_clauses=[{"rank": 0}, None])]},
        ]:
            self.respond(result)
            with self.assertRaises(gateway.GatewayError):
                gateway.search("Lewis", "maverick")

    def test_query_bounds_and_corpus_isolation(self):
        for args in [("", "maverick"), ("hello", "other"), ("foo", "assembly", 0),
                     ("foo", "assembly", 65), ("x" * 2049, "assembly")]:
            with self.assertRaises(gateway.GatewayError):
                gateway.search(*args)
        for invalid in [[], [dict(self.rows[0], alert="future")], self.rows * 2]:
            self.file.read_text.return_value = json.dumps(invalid)
            with self.assertRaises(gateway.GatewayError):
                gateway.search("Lewis", "maverick")
        self.http.assert_not_called()

    def test_errors_are_redacted_and_no_redirects_or_retries(self):
        for status in (301, 403, 429, 500):
            self.response.status = status
            self.response.read.return_value = b"secret"
            with self.assertRaises(gateway.GatewayError) as error:
                gateway.search("Lewis", "maverick")
            self.assertNotIn("secret", str(error.exception))
            self.assertNotIn("conn_example", str(error.exception))
        self.assertEqual(self.client.request.call_count, 4)
        self.response.read.assert_not_called()
        self.client.request.side_effect = TimeoutError("secret")
        with self.assertRaises(gateway.GatewayError) as error:
            gateway.search("Lewis", "maverick")
        self.assertNotIn("secret", str(error.exception))

    @patch("pinecone_gateway.time.sleep")
    def test_early_interruption_retries_one_read(self, pause):
        self.client.request.side_effect = [ConnectionResetError("private"), None]
        self.respond({"matches": [self.hit()]})
        self.assertEqual(gateway.search("Lewis", "maverick")[0]["id"], "m1")
        self.assertEqual(self.client.request.call_count, 2)
        self.assertEqual(self.client.close.call_count, 2)
        pause.assert_called_once_with(0.2)

    @patch("pinecone_gateway.time.sleep")
    def test_persistent_interruption_is_bounded_and_redacted(self, pause):
        self.client.request.side_effect = ConnectionResetError("private")
        with self.assertRaises(gateway.GatewayError) as error:
            gateway.search("Lewis", "maverick")
        self.assertNotIn("private", str(error.exception))
        self.assertEqual(self.client.request.call_count, 2)
        pause.assert_called_once()

    @patch("pinecone_gateway.time.monotonic", side_effect=[0, 3])
    def test_slow_interruption_does_not_repeat(self, _clock):
        self.client.request.side_effect = ConnectionResetError("private")
        with self.assertRaises(gateway.GatewayError):
            gateway.search("Lewis", "maverick")
        self.client.request.assert_called_once()

    def test_write_interruption_never_repeats(self):
        self.client.request.side_effect = ConnectionResetError("private")
        with self.assertRaises(gateway.GatewayError):
            gateway._request(gateway.DOCS + "/upsert", {"documents": []})
        self.client.request.assert_called_once()

    def test_write_commands_need_explicit_confirmation(self):
        for action in ("create", "seed"):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(StringIO()):
                gateway.main([action])
        self.http.assert_not_called()

    def test_create_starter_compatible_index_only_if_missing(self):
        self.respond({"indexes": []}, {}, {"indexes": [self.index]}, self.index)
        gateway._create()
        payload = json.loads(self.client.request.call_args.args[2])
        self.assertEqual(payload["deployment"]["region"], "us-east-1")
        self.assertEqual(payload["read_capacity"], {"mode": "OnDemand"})
        self.assertEqual(payload["schema"]["fields"]["text"]["embed"]["model"], "llama-text-embed-v2")
        gateway._create()
        self.assertEqual([call.args[0] for call in self.client.request.call_args_list],
                         ["GET", "POST", "GET", "GET"])

    def test_refuse_other_indexes_unready_and_partial_seed(self):
        self.respond({"indexes": [{"name": "other"}]}, dict(self.index, status={"ready": False}),
                     self.index, {"upserted_count": 1})
        with self.assertRaises(gateway.GatewayError):
            gateway._create()
        with self.assertRaises(gateway.GatewayError):
            gateway._seed()
        self.assertEqual(self.client.request.call_count, 2)
        with self.assertRaises(gateway.GatewayError):
            gateway._seed()

    def test_seed_only_sends_draft_fields_and_verify_checks_hits(self):
        self.respond(self.index, {"upserted_count": 2}, {"matches": [self.hit(1)]},
                     {"matches": [self.hit()]}, {"matches": []})
        self.assertEqual(gateway._seed()["accepted"], 2)
        _, path, body, _ = self.client.request.call_args.args
        self.assertTrue(path.endswith("/documents/upsert"))
        docs = json.loads(body)["documents"]
        self.assertEqual(docs[0], {"_id": "m1", "station": "maverick", "source": self.source,
                                   "text": "Lewis Courtyard entrance."})
        verified = gateway._verify()
        self.assertEqual([x["id"] for x in verified["known_draft_checks"]], ["a1", "m1"])
        with self.assertRaises(gateway.GatewayError):
            gateway._verify()

    def test_private_probe_requires_positive_search_and_negative_list(self):
        with patch.object(gateway, "_verify") as verify:
            self.response.status = 403
            self.assertIn("403", gateway._probe()["index_list"])
            verify.assert_called_once()
            self.response.status = 200
            self.respond({"indexes": []})
            with self.assertRaises(gateway.GatewayError):
                gateway._probe()
