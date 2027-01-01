import json
import unittest
from unittest.mock import patch

from tools import replay, showcase


class ShowcaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.replay = replay.page()

    def test_build_uses_current_replay_and_is_self_contained_without_video(self):
        with patch.object(replay, "page", return_value=self.replay):
            page = showcase.build()
        marker = '<script type="application/json" id="recording">'
        def payload(html):
            return html.split(marker, 1)[1].split('</script>', 1)[0]
        self.assertEqual(payload(page), payload(self.replay))
        self.assertIn("connect-src 'none'", page)
        self.assertNotIn("data:video", page)
        for k in ("brief", "fullDesk", "walkStage", "backBrief", "tryBusan", "shiftNorway",
                  "walkMetrics", "walkOutcomes", "fieldAudit", "walkDecision", "decisionAudit", "headingAudit",
                  "clockAudit", "clockPeriod", "clockStudy", "clockClose", "shortlistAudit", "shortStudy",
                  "shortClose", "shortStation", "shortRules", "verifyReview", "minuteAudit", "minuteReview",
                  "minuteBody", "minuteNext", "minuteBack", "minuteClose", "minuteRestart"):
            self.assertEqual(page.count('id="' + k + '"'), 1)
        self.assertNotRegex(page, r'(?:src|href)="/|pcsk_|DL1-|private-reviews/')
        audit = json.loads(page.split('id="fieldAudit">', 1)[1].split('</script>', 1)[0])
        self.assertEqual(len(audit["rows"]), 268)
        self.assertNotIn("field-2026", page)
        timing = json.loads(page.split('id="clockAudit">', 1)[1].split('</script>', 1)[0])
        self.assertEqual(timing["incident"]["delay"], 11491)
        totals = timing["periods"].pop("all")
        self.assertEqual(list(timing["periods"]), list(map(str, range(2021, 2027))))
        for key, n in totals.items():
            self.assertEqual(n, sum(year[key] for year in timing["periods"].values()))
        self.assertEqual((totals["ids"], totals["clock"], totals["stale"]), (12348, 885, 358))
        self.assertNotIn("clockAudit", payload(page))
        story = json.loads(page.split('id="minuteAudit">', 1)[1].split('</script>', 1)[0])
        self.assertEqual(story["baseline"], ["m03"])
        self.assertEqual(story["holds"], ["m03", "m01"])
        self.assertEqual(story["lead"], "m05")
        due = timing["incident"]["due"]
        self.assertEqual(story["boundary"], [dict(at=due-1, checked=True, action="hold"),
                                             dict(at=due, checked=False, action="review")])
        first = timing["incident"]["update"]
        self.assertEqual(story["edits"], [[first, "695483"], [first+14, "695484"]])
        self.assertNotIn("minuteAudit", payload(page))
        shift = json.loads(page.split('id="shiftAudit">', 1)[1].split('</script>', 1)[0])
        self.assertNotIn("shiftAudit", payload(page))
        self.assertEqual(shift, showcase.shift_demo.build(json.loads(payload(self.replay))))

    def test_landing_matches_film_evidence_and_defers_video_loading(self):
        with patch.object(replay, "page", return_value=self.replay):
            page = showcase.build()

        def recording(key):
            return json.loads(page.split(f'id="{key}">', 1)[1].split('</script>', 1)[0])

        intro = page.split('id="arrival">', 1)[1].split('<div id="brief">', 1)[0]
        self.assertIn("media-src 'self';", page)
        self.assertIn('href="Detour-Loop-Refined.mp4"', intro)
        self.assertNotIn('src="Detour-Loop-Refined.mp4"', intro)
        self.assertIn('preload="none"', intro)
        self.assertEqual(intro.count('data-second="'), 7)
        self.assertIn('before riders do.', intro)
        for key in ('minute', 'timing', 'brook', 'copies'):
            self.assertIn(f'href="#{key}"', intro)
        totals = recording('clockAudit')['periods']['all']
        queued = totals['fixed'] - totals['tied']
        self.assertEqual(queued, totals['clock'] + totals['stale'])
        self.assertIn(f"{totals['stale'] / queued:.1%}", intro)
        for n in (queued, totals['ids'], totals['clock'], totals['stale']):
            self.assertIn(f"{n:,}", intro)
        search = recording('shiftAudit')
        supported = sum(bool(q['expected']) for q in search['questions'].values())
        self.assertIn(f"{search['totals']['meaning']['complete']} of {supported}", intro)
        self.assertIn(f"Word search covered {search['totals']['local']['complete']}", intro)
        elm = search['questions']['N48']
        self.assertIn('Brook Lane', elm['question'])
        self.assertEqual(elm['order']['local'], ['elm02', 'elm04'])
        self.assertEqual(elm['order']['meaning'], ['elm02', 'elm01'])
        self.assertEqual(set(elm['expected']), set(elm['order']['meaning']))
        for key, lift in [('elm01', 'E12'), ('elm02', 'E14'), ('elm04', 'E16')]:
            self.assertIn(lift, search['texts'][key])
            self.assertIn(lift, intro)
        trial = search['trials']['m01']
        self.assertEqual(trial['reopened'], trial['after_restore'])
        self.assertEqual(set(trial['reopened']), {'phone', 'poster'})
        self.assertIn(f"{len(trial['reopened'])} of {len(search['uses'])}", intro)

    def test_new_questions_count_the_misses_the_ties_and_the_unsupported_suggestions(self):
        raw = self.replay.split('id="recording">', 1)[1].split('</script>', 1)[0]
        shift = showcase.shift_demo.build(json.loads(raw))
        q = shift["questions"]
        self.assertEqual(len(q), 60)
        self.assertEqual(len({r["station"] for r in q.values()}), 10)
        self.assertEqual(len(shift["texts"]), 114)
        self.assertEqual(sum(not r["expected"] for r in q.values()), 20)
        for method, expected in {
            "local": (15, 8, 42, 120, 40), "text": (15, 12, 47, 119, 40),
            "meaning": (20, 18, 58, 120, 40), "hybrid": (18, 15, 53, 120, 40),
            "ties": (18, 15, 53, 124, 43),
        }.items():
            score = shift["totals"][method]
            self.assertEqual(tuple(score[k] for k in ("one", "pair", "found", "shown", "absent_lines")), expected)
        self.assertEqual(q["N49"]["order"]["text"], ["m06"])
        self.assertEqual(q["N49"]["order"]["local"], q["N49"]["order"]["meaning"])
        self.assertEqual(shift["reused"], 60)
        self.assertEqual(shift["trials"]["m06"]["after_restore"], [])
        self.assertEqual(sum(t["stale"] for t in shift["trials"].values()), 7)

    def test_different_source_text_or_hold_cannot_be_joined_to_saved_searches(self):
        raw = self.replay.split('id="recording">', 1)[1].split('</script>', 1)[0]
        for field in ("text", "action", "basis"):
            recording = json.loads(raw)
            drafts = recording["observations"]["maverick"][1]["drafts"]
            next(r for r in drafts if r["id"] == "m01")[field] = "changed"
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "Boston handoff"):
                showcase.shift_demo.build(recording)

    def test_modified_rankings_or_restart_receipt_fail_closed(self):
        module = showcase.shift_demo
        record = json.loads(module.audit.RESULT.read_bytes())
        record["resume"]["reused"] = 59
        with patch.object(module.audit, "RESULT") as source:
            source.read_bytes.return_value = json.dumps(record).encode()
            with self.assertRaisesRegex(ValueError, "original rankings"):
                module.build({})
        with self.assertRaisesRegex(ValueError, "restart state"):
            module.audit.replay(record)
        record["collect"].pop("N01")
        with self.assertRaisesRegex(ValueError, "Missing or extra response"):
            module.audit.replay(record)

    def test_story_rejects_an_invented_rank_mislabeled_line_or_early_edit(self):
        timing = showcase.clock_audit.demo(showcase.clock_audit.verified_data())
        raw = self.replay.split('id="recording">', 1)[1].split('</script>', 1)[0]
        for field in ("rank", "hold", "heading", "revision", "exit", "estimate"):
            recording = json.loads(raw)
            _, both, _, update = recording["observations"]["maverick"]
            if field == "rank":
                both["additional_review"][0]["rank"] = 1
            elif field == "hold":
                next(d for d in both["drafts"] if d["id"] == "m02")["action"] = "hold"
            elif field == "heading":
                next(n for n in both["notices"] if n["lift"] == "966")["header"] = ""
            elif field == "revision":
                update["notices"][0]["modified"] -= 1
            elif field == "exit":
                both["links"] = [r for r in both["links"] if r["use"] != "exit"]
            else:
                both["notices"][0]["end"] += 1
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "one-minute"):
                showcase.minute_review.build(recording, timing)

    def test_calendar_comparison_rejects_mismatched_year_or_count(self):
        study = showcase.clock_audit.verified_data()
        for key in ("ids", "stale", "ends", "tied", "quiet60"):
            with self.subTest(field=key), self.assertRaises(ValueError):
                copy = {**study, "total": {**study["total"], key: 99999}}
                showcase.clock_audit.demo(copy)

    def test_missing_heading_uses_the_same_notice_and_the_same_draft(self):
        trial = showcase.heading_example()
        self.assertEqual((trial["unit"], trial["alert"], trial["affected"]), ("858", 533160, 121))
        self.assertEqual([(m["action"], m["warnings"], m["links"]) for m in trial["modes"].values()],
                         [("held", 4, 51), ("blocked", 97, 0), ("blocked", 100, 51)])
        rows = showcase.field_loss.saved_rows()
        case, = [v for ref, v in rows if (ref["id"], ref["modified"]) == (trial["alert"], trial["modified"])]
        for key in ("original", "body", "heading"):
            with self.subTest(key=key), patch.object(showcase.field_loss, "saved_rows", return_value=rows), \
                    patch.dict(case[key], {"drafts": {"858": "unchanged"}}), self.assertRaises(ValueError):
                showcase.heading_example()

    def test_decision_cases_are_checked_against_source_text_and_ranks(self):
        for field in ("copy", "rank", "station", "key", "reason", "pool"):
            study = json.loads(self.replay.split('id="recording">', 1)[1].split('</script>', 1)[0])["research"]
            example = next(x for x in study["wide"] if x["id"] == "glenR04")
            if field == "copy":
                example["docs"][1]["text"] += "Extra"
            if field == "rank":
                example["bm25"].reverse()
            if field == "station":
                example["station"] = "elsewhere"
            if field == "key":
                example["expected"] = []
            if field == "reason":
                example["reason"] = "Look elsewhere"
            if field == "pool":
                study["wide"].remove(example)
            with self.subTest(field=field), self.assertRaises(ValueError):
                showcase.second_look.compare("follow", study)

    def test_outcome_charts_cannot_drift_from_the_replay(self):
        for case in ("cache", "queue", "strict", "station", "timing"):
            study = json.loads(self.replay.split('id="recording">', 1)[1].split('</script>', 1)[0])["research"]
            if case == "cache":
                study["workload"]["counts"]["reused"] -= 1
            if case == "queue":
                study["impact"]["cases"][0]["methods"]["revised"].pop()
            if case == "strict":
                study["impact"]["methods"]["number"]["strict"]["tp"] += 1
            if case == "station":
                study["bulletins"][0]["station"] = "elsewhere"
            if case == "timing":
                study["workload"]["cached_ms"].pop()
            with self.subTest(case=case), self.assertRaises(ValueError):
                showcase.check_outcomes(study)

    def test_missing_current_exercise_is_rejected(self):
        for old in ('id="shiftNorway"', 'id="tryBusan"', "connect-src 'none'"):
            with self.subTest(old=old), self.assertRaises(ValueError):
                showcase.validate(self.replay.replace(old, 'removed', 1))

    def test_story_cannot_silently_disagree_with_saved_evidence(self):
        start, marker, tail = self.replay.partition('<script type="application/json" id="recording">')
        raw, end, rest = tail.partition('</script>')
        for field in ('outcomes', 'ranking', 'snapshot', 'coverage', 'recheck'):
            data = json.loads(raw)
            study = data["research"]
            if field == 'outcomes':
                study["busan"]["pairs"][0]["outcomes"][1]["cycle"] = False
            if field == 'ranking':
                data["observations"]["maverick"][1]["additional_review"][0]["rank"] = 4
            if field == 'snapshot':
                data["observations"]["maverick"][1]["status"] = 'unknown'
            if field == 'coverage':
                study["depth"]["follow"]["summary"]["combined"]["complete"] = 26
            if field == 'recheck':
                data["observations"]["maverick"][2]["drafts"][0]["action"] = 'unchanged'
            with self.subTest(field=field), self.assertRaises(ValueError):
                showcase.validate(start + marker + json.dumps(data) + end + rest)
