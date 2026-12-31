"""No provider calls or private documents."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from citation_search import rank, search, gateway


def results():
    return [{"id": key, "score": value, "ranks": {"bm25": word, "semantic": meaning}}
            for key, value, word, meaning in [
                ("a", .033, 1, 1), ("b", .032, 2, 3), ("c", .032, 3, 2), ("d", .01, None, 4)]]


class ReviewRankingTests(TestCase):
    def setUp(self):
        self.pool = {k: {"station": "pier", "id": k, "text": "Test " + k} for k in "abcd"}
        self.q = {"id": "request", "station": "pier", "query": "Where can I board?"}

    def test_tied_second_survives_either_order(self):
        hits = results()
        a = rank(hits, self.pool)
        self.assertEqual(a.text, tuple("abc"))
        self.assertEqual(a.meaning, tuple("acbd"))
        self.assertEqual(a.first_read, tuple("abc"))
        hits[1], hits[2] = hits[2], hits[1]
        self.assertEqual(rank(hits, self.pool).first_read, tuple("acb"))
        hits[2]["score"] -= 1e-12
        self.assertEqual(rank(hits, self.pool).first_read, tuple("ac"))
        for item in hits:
            item["score"] = .01
        self.assertEqual(len(rank(hits, self.pool).first_read), 4)

    def test_reject_incomplete_or_corrupt_responses(self):
        for fault in ({"score": float("nan")}, {"score": .044}, {"id": "d"}, {"id": "x"},
                      {"ranks": {"bm25": 1, "semantic": 2}}, {"ranks": {"bm25": 4, "semantic": 2}},
                      {"ranks": {"bm25": 3, "semantic": False}}, {"extra": "not allowed"}):
            hits = results()
            hits[2].update(fault)
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                rank(hits, self.pool)
        for hits in ([], results()[:-1], results() + [results()[0]]):
            with self.assertRaises(ValueError):
                rank(hits, self.pool)

    def test_one_sanitized_gateway_call_no_fallback(self):
        source = "wide-v1-" + "0" * 64
        with patch.object(gateway, "_mode", return_value="hybrid"), patch.object(
                gateway, "_rank_documents", return_value=results()) as check:
            self.assertEqual(search(self.q, self.pool, source), results())
            check.assert_called_once_with(self.q["query"], "pier", 4, self.pool, source, True)
            wrong = deepcopy(self.pool)
            wrong["b"]["station"] = "elsewhere"
            for q, pool in ((dict(self.q, expected=[]), self.pool), (self.q, wrong)):
                with self.assertRaises(ValueError):
                    search(q, pool, source)
            check.assert_called_once()
            check.side_effect = gateway.GatewayError("Unavailable")
            with self.assertRaises(gateway.GatewayError):
                search(self.q, self.pool, source)
            self.assertEqual(check.call_count, 2)
