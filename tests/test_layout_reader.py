import unittest

from tools.read_outage import read


class LayoutTest(unittest.TestCase):
    def test_staff_warning(self):
        text = "LIFTS\nLift B: Renovation work will take place on Wednesday."
        self.assertEqual(read(text, "layout")["recommended_ids"], [])

    def test_unrelated_leg(self):
        text = ("Consider other options.\nLeg\tFacilities\nHall\tLift RJ 501 Working\n"
                "Exit\tLift South 010 RA Out-of-service Or Lift Way / Square RH 062 Working")
        result = read(text, "layout")
        self.assertEqual(result["recommended_ids"], ["RH062"])
        self.assertEqual(result["source_forms"]["RH062"], "RH 062")

    def test_ordinary_status_is_not_a_recommendation(self):
        text = "Service report\nLevel\tFacilities\nLounge\tLift GY 1 Closed Or Lift GY 2 Working"
        self.assertEqual(read(text, "layout")["recommended_ids"], [])

    def test_suspended_lift_heading(self):
        text = ("25 January\nFriday\nto\n27 January\nSunday\nLift No. L4\n"
                "Service of lift No. L4 will be suspended during maintenance.")
        self.assertEqual(read(text, "layout")["recommended_ids"], [])

    def test_list_heading(self):
        text = "Alternative routes\nPlease use one of the following:\nStairs\nLifts 6 and 7 in the lobby"
        self.assertEqual(read(text, "layout")["recommended_ids"], ["6", "7"])
