import unittest

from tools.read_outage import read


class GroupTest(unittest.TestCase):
    def test_literal_ranges(self):
        for raw in ("03–05", "4 to 7", "12-15", "01 through 04"):
            with self.subTest(raw=raw):
                text = f"Lift 9 is offline. Please use lifts {raw} instead."
                result = read(text, "groups")
                self.assertEqual(len(result["recommended_ids"]), 1)
                key, = result["recommended_ids"]
                self.assertEqual(result["source_forms"][key], raw)
                (a, b), = result["source_spans"][key]
                self.assertEqual(text[a:b], raw)

    def test_floor_is_not_endpoint(self):
        self.assertEqual(read("Take lift 4 to 7.", "groups")["recommended_ids"], ["4"])

    def test_schedule(self):
        self.assertEqual(read("Technicians will proceed with elevator R9 in order.", "groups")["recommended_ids"], [])

    def test_two_legs(self):
        result = read("Take lift 4 and then use elevator Q8.", "groups")
        self.assertEqual(result["recommended_ids"], ["4", "Q8"])

    def test_mixed_uses(self):
        report = read("Lift Nos. 7 to 9 are closed. Please use lift Nos. 2 to 5.", "groups")
        self.assertEqual([report["source_forms"][k] for k in report["recommended_ids"]], ["2 to 5"])
