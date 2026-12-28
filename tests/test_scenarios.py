"""24 constructed scenarios. Keep separate from the independent historical study.

Each expected edge names a source facility, a target facility and a purpose.
A conflict is a reason for editorial review. No scenario certifies accessibility.
"""
from copy import deepcopy
import unittest

from engine import inspect


NOW = 1770372300


def notice(lift, text="", *, key=None, **fields):
    row = dict(id=key or f"alert-{lift}", lift=str(lift), station="test",
               modified=NOW-90, start=NOW-120, end=NOW+600, closed=None,
               header=f"Test Station Elevator {lift} unavailable", text=text)
    row.update(fields)
    return row


class Scenario(unittest.TestCase):
    def check(self, rows, status, *expected):
        original = deepcopy(rows)
        result = inspect(rows, NOW)
        self.assertEqual(rows, original, "Review must preserve its archived inputs")
        self.assertEqual(result["status"], status)
        self.assertIsNone(result["revision"], "No verified replacement in these scenarios")
        for record in result["notices"]:
            self.assertLessEqual(record["modified"], NOW)
            self.assertTrue(record.get("closed") is None or record["closed"] <= NOW)
        actual = []
        for edge in result["conflicts"]:
            actual.append((int(edge["from"]), int(edge["to"]), edge["use"]))
            source = next(n for n in result["notices"] if n["id"] == edge["source"])
            offset = edge["offset"]
            self.assertEqual(source["text"][offset:offset+edge["length"]], edge["to"])
        self.assertCountEqual(actual, expected)
        return result


class Conflicts(Scenario):
    def test_reciprocal_pair(self):
        self.check([notice(401, "Use Elevator 402."), notice(402, "Use Elevator 401.")],
                   "loop", (401, 402, "access"), (402, 401, "access"))

    def test_cross_station_exit_only(self):
        first = notice(403, "To board: use Lift 404.\nTo exit: use Downtown Elevator 405.")
        result = self.check([first, notice(405, station="downtown")],
                            "conflict", (403, 405, "exit"))
        self.assertIn("404", result["unverified"])

    def test_temporarily_unverified_alternative(self):
        result = self.check([notice(406, "Use elevators 407 or 408."), notice(408)],
                            "conflict", (406, 408, "access"))
        self.assertEqual(result["unverified"], ["407"])

    def test_required_sequence(self):
        self.check([notice(409, "To transfer, take lifts #410 and #411."),
                    notice(410), notice(411)], "conflict",
                   (409, 410, "transfer"), (409, 411, "transfer"))

    def test_published_exactly_now(self):
        self.check([notice(412, "To enter, use lift 413."), notice(413, modified=NOW)],
                   "conflict", (412, 413, "enter"))

    def test_impact_starts_now(self):
        self.check([notice(414, "Use Elevator 415."), notice(415, impact_start=NOW)],
                   "conflict", (414, 415, "access"))

    def test_unordered_revisions_replace_old_text(self):
        newest = notice(416, "To board: take lift 417.", modified=NOW-1)
        self.check([newest, notice(417), notice(416, "Use Elevator 418.")],
                   "conflict", (416, 417, "board"))

    def test_no_future_update_or_closure_leak(self):
        update = notice(419, "Use the temporary shuttle.", modified=NOW+1)
        result = self.check([notice(419, "Use elevator 420."), update, notice(420, closed=NOW+60)],
                            "conflict", (419, 420, "access"))
        self.assertNotIn("shuttle", str(result))

    def test_two_step_dependency(self):
        self.check([notice(421, "Take Lift 422."), notice(422, "Take Lift 423."), notice(423)],
                   "conflict", (421, 422, "access"), (422, 423, "access"))

    def test_alias_and_punctuation(self):
        self.check([notice(424, "TO EXIT: Take ELV. #425."), notice(425)],
                   "conflict", (424, 425, "exit"))

    def test_contrasting_instructions_in_one_sentence(self):
        self.check([notice(426, "Avoid lift 427, use lift 428 instead."), notice(427), notice(428)],
                   "conflict", (426, 428, "access"))

    def test_shared_numeric_prefix(self):
        self.check([notice(429, "Take Elevator 4301."), notice(430), notice(4301)],
                   "conflict", (429, 4301, "access"))


class Controls(Scenario):
    def test_announcement_overlap_without_impact_overlap(self):
        # Both published now. Their actual work periods meet at a boundary.
        current = notice(431, "Use lift 432.", impact_start=NOW-60, impact_end=NOW+120)
        later = notice(432, "Use lift 431.", impact_start=NOW+120, impact_end=NOW+360)
        self.check([current, later], "limited")

    def test_exclusion_is_not_advice(self):
        self.check([notice(433, "Do not use elevator 434. Take lift 435."), notice(434)],
                   "limited")

    def test_descriptive_reference(self):
        self.check([notice(436, "Elevator 437 remains unavailable."), notice(437)], "limited")

    def test_target_withdrawn_at_boundary(self):
        self.check([notice(438, "Use elevator 439."), notice(439, closed=NOW)], "limited")

    def test_reference_to_own_outage(self):
        self.check([notice(440, "Maintenance on elevator 440. Use the other exit.")], "limited")

    def test_superseded_text_cannot_reappear(self):
        old = notice(441, "Use lift 442.")
        new = notice(441, "Contact station staff.", modified=NOW-1)
        self.check([old, new, notice(442)], "limited")


class Uncertain(Scenario):
    def test_missing_source(self):
        self.check([], "unknown")

    def test_future_only(self):
        result = self.check([notice(443, "Use the shuttle.", modified=NOW+1)], "unknown")
        self.assertFalse(result["notices"])

    def test_expired_exactly_at_cutoff(self):
        self.check([notice(444, "Use lift 445."), notice(445, end=NOW)], "unknown")

    def test_missing_start(self):
        self.check([notice(446, "Use lift 447."), notice(447, start=None)], "unknown")

    def test_reversed_interval(self):
        self.check([notice(448, "Use lift 449."), notice(449, start=NOW-30, end=NOW-60)],
                   "unknown")

    def test_archived_open_end_with_synthetic_counterpart(self):
        # MassDOT via MBTA LAMP, public 351444 timing and paraphrased text.
        # The second row is invented. A 2020 open end does not prove a 2026 closure.
        old = notice(965, "Use Elevator 966.", key="351444", station="maverick",
                     modified=1577964211, start=1577964211, end=None)
        self.check([old, notice(966, "Use elevator 965.", station="maverick")], "unknown")


if __name__ == "__main__":
    unittest.main()
