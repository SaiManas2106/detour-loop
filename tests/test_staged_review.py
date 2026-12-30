import http.client
import threading
import unittest
from unittest.mock import patch

from app import Handler, ThreadingHTTPServer
from tools import staged_review as study


class ReadingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.build()

    def test_expansions_and_absence_cost(self):
        for split, expected in {
            "test": (3, 35, 238, 79, 260, 18, 180, 252, 362),
            "follow": (2, 36, 274, 92, 290, 20, 216, 276, 438)
        }.items():
            groups = self.data["summary"][split]
            p = groups["pine"]
            self.assertEqual((p["first"]["incomplete"], p["pairs"]["found"],
                              p["pairs"]["lines"], p["pairs"]["expansions"],
                              p["rest"]["lines"], p["rest"]["expansions"], p["pairs"]["absence_lines"],
                              groups["word"]["pairs"]["lines"], groups["source"]["pairs"]["lines"]), expected)
            for m in groups.values():
                self.assertEqual(m["pairs"]["found"], m["full"]["required"])
                self.assertEqual(m["withdrawals"]["complete"], 0)
                self.assertEqual(m["withdrawals"]["incomplete"], expected[1])
                self.assertEqual(m["withdrawals"]["lines"], 11*expected[1])

    def test_simulation_never_uses_an_absent_line(self):
        self.assertEqual(study.simulate(["a","b","c"], ["c"])["lines"], 3)
        self.assertEqual(study.simulate(["a","b","c"], [])["lines"], 3)
        self.assertEqual(study.simulate(["a","b","c"], ["a","z"])["incomplete"], 1)
        for order, truth in [(["a","a"], []), (["a","b"], ["a","a"]), (["a"], [])]:
            with self.assertRaises(ValueError):
                study.simulate(order, truth)

    def test_offline_copy_escapes_data_and_has_no_transfer(self):
        doc = study.page({"example": "</script><textarea>injection"}, portable=True).decode()
        self.assertNotIn("</script><textarea>", doc)
        self.assertIn("connect-src 'none'", doc)
        self.assertIn("script-src 'sha256-", doc)
        for fragment in ("fetch(", "localStorage", "sessionStorage", 'href="/', 'src="/', "eval("):
            self.assertNotIn(fragment, doc)

    def test_page_only_available_on_local_desk(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for local in (True, False):
                for path in ("/", "/evidence", "/evidence.css", "/evidence.js"):
                    client = http.client.HTTPConnection(*server.server_address, timeout=10)
                    try:
                        with patch("app.evidence_page", return_value=b"practice"):
                            client.request("GET", path, headers={} if local else {"Host":"example.invalid"})
                            response = client.getresponse()
                            self.assertEqual(response.status, 200 if local or path=="/" else 404)
                            data = response.read()
                            if path=="/":
                                self.assertEqual(b'href="/evidence"' in data, local)
                            if path=="/evidence" and local:
                                self.assertEqual(data, b"practice")
                    finally:
                        client.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(3)
