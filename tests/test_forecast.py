"""Editorial replay, split boundaries and offline forecast checks."""
import json
from pathlib import Path
import tempfile
import unittest

from tools import forecast as f


def notice(lift, **changes):
    return f.Notice(int(lift),10_000,10_000,None,"ELEVATOR_CLOSURE",str(lift),
                    9_970,None,f"Test Elevator {lift} unavailable.", "Use elevator 902.")._replace(**changes)


class ForecastTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=f.verify()

    def test_feature_clock_does_not_leak_future(self):
        new=notice(901)
        neighbor=notice(902,text="Use elevator 901.")
        features=f.features(new,[neighbor])
        self.assertTrue(features.endswith("111"))
        self.assertEqual(features,f.features(new._replace(closed=10_050),[
            neighbor._replace(closed=10_080),neighbor._replace(modified=10_010,text="A replacement")]))
        self.assertEqual(f.features(new,[]),f.features(new,[neighbor._replace(modified=10_010)]))

    def test_latest_revision_wins_and_old_signals_expire(self):
        initial=notice(901)
        old=notice(902,created=9_000,modified=9_000,text="Use elevator 901.")
        self.assertTrue(f.features(initial,[old]).endswith("111"))
        for last in [old._replace(modified=9_800,closed=9_800),old._replace(modified=9_800,start=11_000),
                     old._replace(modified=9_800,end=10_000),old._replace(modified=9_800,kind="other")]:
            self.assertEqual(f.features(initial,[old,last]),f.features(initial,[]))
        stale=old._replace(created=2_799,modified=2_799,start=2_700)
        self.assertEqual(f.features(initial,[stale]),f.features(initial,[]))

    def test_initial_message_required(self):
        for row in [notice(901,modified=10_001),notice(901,header="No ID"),
                    notice(901,closed=10_000),notice(901,end=10_000),notice(901,start=None)]:
            with self.assertRaises(ValueError):
                f.features(row,[])

    def test_outcome_horizon_and_whitespace(self):
        r=notice(901)
        ignored=[r._replace(modified=10_001,text="USE   ELEVATOR 902. "),
                 r._replace(modified=10_600,end=11_000),r._replace(modified=13_601,text="Too late.")]
        self.assertIsNone(f.outcome(r,ignored))
        self.assertIsNone(f.outcome(r,[r._replace(modified=12_000,closed=12_000,text="Closed.")]))
        self.assertEqual(f.outcome(r,ignored+[r._replace(modified=13_600,header="Updated.")]),13_600)

    def test_purge_and_month_reserve(self):
        self.assertEqual(f.segment(f.jan(2025)-1),("validation",f.jan(2025)))
        self.assertEqual(f.segment(f.STOP-1),("2026",f.STOP))
        with self.assertRaises(ValueError):
            f.segment(f.STOP)
        t=f.jan(2025)
        rows=[notice(901,created=t-3600,modified=t-3600),notice(902,created=t,modified=t)]
        self.assertEqual(f.extract(rows)["excluded"]["validation"]["boundary"],1)

    def test_calibration_and_score_totals(self):
        for split in self.report["splits"].values():
            for method in ("constant","baseline","model"):
                score=split[method]
                bins=score["calibration"].values()
                self.assertEqual(sum(r["n"] for r in bins),split["n"])
                self.assertEqual(sum(r["events"] for r in bins),split["events"])
                self.assertLessEqual(score["found"],min(score["flagged"],split["events"]))
                self.assertLessEqual(score["flagged"]+score["abstained"],split["n"])
            self.assertEqual(split["constant"]["auc"],0.5)

    def test_threshold_and_support(self):
        self.assertEqual(f.priority(0.9,19),"abstain")
        self.assertEqual(f.priority(0.05,20),"review_first")
        self.assertEqual(f.priority(0.049,20),"unranked")
        self.assertEqual(self.report["example"]["priority"],"abstain")

    def test_offline_snapshot(self):
        with tempfile.TemporaryDirectory() as root:
            file=Path(root)/"case.json"
            payload=dict(initial=notice(901)._asdict(),neighbors=[])
            file.write_text(json.dumps(payload),encoding="utf-8")
            self.assertEqual(f.new_case(file,self.report)["priority"],"abstain")
            payload["context_complete"]=True
            file.write_text(json.dumps(payload),encoding="utf-8")
            self.assertEqual(f.new_case(file,self.report),f.predict(notice(901),[],self.report))
