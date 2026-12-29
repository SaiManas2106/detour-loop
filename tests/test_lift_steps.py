import itertools
import unittest

import lift_steps as steps
from notice_demo import inspect
from tools import read_outage


class LiftStepTests(unittest.TestCase):
    def test_all_orders_and_positions(self):
        # Exhaustive short sequences, including repeated movements. Different
        # wordings represent the same decided action. No station names needed.
        def read(values, paraphrase=False):
            verb = "Ride an elevator " if paraphrase else "Take the lift "
            return steps.extract(" ".join(verb+v+"." for v in values))

        for length in range(1,6):
            for moves in itertools.product(("down","up"),repeat=length):
                source=read(moves)
                control=steps.compare(source,read(moves,True))
                self.assertEqual(control["status"],"same")
                self.assertTrue(control["hold"])
                for pos,value in enumerate(moves):
                    flip=moves[:pos]+("up" if value=="down" else "down",)+moves[pos+1:]
                    changed=steps.compare(source,read(flip,True))
                    self.assertEqual(changed["first"],pos+1)
                    self.assertTrue(changed["hold"])
                    deleted=moves[:pos]+moves[pos+1:]
                    omission=steps.compare(source,read(deleted))
                    self.assertEqual(omission["status"],"different" if deleted else "manual")
                    self.assertTrue(omission["hold"])

    def test_first_visible_difference_is_not_always_deleted_line(self):
        a=steps.extract("Use the lift down. Take the lift down. Take the lift up.")
        b=steps.extract("Take the lift down. Take the lift up.")
        self.assertEqual(steps.compare(a,b)["first"],2)
        self.assertEqual(steps.compare(b,a)["first"],2)

    def test_conditions_or_warnings_do_not_become_positive_directions(self):
        source=steps.extract("Ride the elevator up.")
        for t in ("Do not use the lift up.", "Never take the elevator down.",
                  "Take the lift up or take the stairs.", "If possible, take the lift down.",
                  "Take the lift up. Change to the other lift.", "Take the lift down. It is closed.",
                  "Le quai est inaccessible."):
            with self.subTest(t=t):
                check=steps.compare(source,steps.extract(t))
                self.assertTrue(check["hold"])
                self.assertEqual(check["status"],"manual")
                self.assertEqual(check["draft"],[])

    def test_no_numbers_inferred_from_platforms(self):
        s="Use the lift up to platforms 10A/11B. Ride an elevator down to the exit."
        sample=inspect(s,s.replace("10A/11B","5/6"))
        self.assertEqual(sample["movements"]["status"],"platforms")
        self.assertEqual(sample["steps"]["platforms"],["10A/11B"])
        self.assertEqual(sample["suggested"],[])
        self.assertTrue(sample["movements"]["hold"])
        self.assertEqual(read_outage.read(s,"copy")["steps"],sample["steps"])

    def test_offsets_and_non_actions(self):
        text="🚆  Take THE LIFT DOWN. Then use an elevator up."
        for hit in steps.extract(text)["moves"]:
            a,b=hit["span"]
            self.assertEqual(text[a:b].lower(),hit["move"])
        for t in ("Platform 5, lift 7", "The elevator is down.", "Take the lift up to 5 passengers.",
                  "Use the lift upstairs.", "Lift down for repair.", "Take the stairs down."):
            self.assertIsNone(steps.extract(t))
        self.assertIsNone(steps.compare(None,steps.extract(text)))

    def test_landmark_between_equipment_and_movement(self):
        for marker in ("near the red kiosk", "at Exit R (Harbor Rd & Wharf Way)", "beside gate 32"):
            t=f"Ride the elevator {marker} down to the tram."
            step,=steps.extract(t)["moves"]
            a,b=step["span"]
            self.assertEqual(step["move"],"down")
            self.assertEqual(t[a:b],"down")
        for marker in ("near the gate then walk", "beside a ramp leading", "at exit 2 and climb"):
            self.assertTrue(steps.extract(f"Use the lift {marker} up the hill.")["manual"])

    def test_adjacent_is_context_only_if_the_whole_line_is_clear(self):
        for noun in ("nearby working lift", "other elevator", "adjacent in-service lift"):
            text=f"1. Use the {noun}.\n2. Take the lift down."
            self.assertEqual([x["move"] for x in steps.extract(text)["moves"]],["down"])
            self.assertTrue(steps.extract("Never "+text)["manual"])
        self.assertTrue(steps.extract("Use the other lift to reach the plaza. Take the lift down.")["manual"])

    def test_movements_do_not_suppress_id_or_exit_conflicts(self):
        s="Use lift 3 near exit 5. Take the lift down to the train."
        p=inspect(s,s.replace("5","6"),"7")
        self.assertEqual(p["movements"]["status"],"manual")
        self.assertEqual(p["copied"]["status"],"check")
        self.assertEqual(p["copied"]["missing"],["3"])
        self.assertEqual(p["comparison"]["missing"],["5"])
        self.assertEqual(p["comparison"]["extra"],["6"])
        self.assertTrue(p["movements"]["hold"])

    def test_explicit_lift_and_exit_are_independent(self):
        source="Lift 7 unavailable. Use lift 3 near exits 5 and 9. Take the lift down."
        p=inspect(source,source.replace("5","6"),"7")
        self.assertTrue(p["copied"]["hold"])
        self.assertEqual(p["comparison"]["source"],["5","9"])
        self.assertEqual(p["comparison"]["draft"],["6","9"])
        self.assertEqual(p["suggested"],["3"])
        for item in p["places"]:
            a,b=item["span"]
            self.assertEqual(item["key"],source[a:b])
        for t in ("Use lift 3 near exit 3-4.","Do not use lift 3 near exit 1.",
                  "Use lift 3 near exit 5 instead of exit 3.","Take bus 3 near exit 8."):
            self.assertFalse(inspect(t)["places"],t)
