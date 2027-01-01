"""Live claims must match evidence. These tests never access external services."""
from collections import Counter
import json
from unittest import TestCase

from tools import change_audit, entry_check as gate, reader_coverage
import revision_check


class ReleaseTests(TestCase):
    def test_judge_rehearsal_keeps_submission_material_out(self):
        from tools import judge_rehearsal as drill
        text = drill.SOURCE.read_text(encoding="utf-8")
        questions = drill.parse(text)
        self.assertEqual(len(questions), 14)
        self.assertEqual(len({c[k] for c in questions for k in ("question", "follow")}), 28)
        page = drill.build()
        self.assertIn("connect-src 'none'", page)
        self.assertNotRegex(page, r"@CARDS@|<form|@flydotio|navigator\.|localStorage|submit\(|Submission-|DL1-")
        self.assertNotIn(gate.FORM, page)
        for ref in ("https://example.org/", "verification.md#typo", "../../.git/config", "private.md"):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                drill.link(ref)
        for bad in (text.replace("## The AI", "## Other"), text.replace(questions[0]["question"], ""),
                    text.replace(questions[-1]["reply"], "word " * 34)):
            with self.assertRaises(ValueError):
                drill.parse(bad)

    def test_sprite_comparison_detects_content_change(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        gate.check_sprite_files()
        with TemporaryDirectory() as work:
            root = Path(work)
            for name in gate.SPRITE_FILES:
                target = root / name
                target.parent.mkdir(exist_ok=True)
                target.write_bytes((gate.ROOT / name).read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            gate.check_sprite_files(root)
            (root / "data/bulletins.json").write_bytes(b"[]")
            with self.assertRaisesRegex(ValueError, "Sprite comparison"):
                gate.check_sprite_files(root)

    def test_published_claims_match_actual_evidence(self):
        # Build in memory, so clean checkouts do not need artifacts or network access.
        from tools import showcase
        html = showcase.build()
        trace = json.loads((gate.ROOT / "data/sprite-trace.json").read_bytes())
        panel = gate.change_audit.nv.entries()
        counts = gate.evidence(html, trace, panel)
        self.assertEqual((counts["pairs"], counts["rest"], counts["pair_clicks"], counts["rest_clicks"]),
                         (512, 550, 171, 38))
        self.assertEqual((counts["panel"], counts["expanded"], counts["eligible"], counts["operators"]), (205, 213, 14, 8))
        self.assertEqual((counts["holds"], counts["rechecks"], counts["retries"], counts["rejects"]), (12, 22, 22, 22))
        b = counts["briefing"]
        self.assertEqual((b["pine"], b["word"], b["answerable"], b["flagged"], b["events"]), (47, 43, 52, 8, 14))
        self.assertEqual((counts["marks"]["clocks"], counts["marks"]["rejected"]), (5, 30))
        watch = counts["watch"]
        self.assertEqual((watch["checks"], watch["windows"], watch["rejected"], watch["delay"]), (4269, 23, 18, 14))
        c = counts["clock"]
        self.assertEqual((c["ids"], c["tasks"], c["clock"], c["stale"], c["gap"]),
                         (12348, 32622, 885, 358, "3 h 11 min 31 s"))
        boston = gate.block(html, "recording")["observations"]["maverick"]
        for field, bad in (("connector", "cached"), ("at", 0), ("version", "stale"), ("held", [])):
            with self.subTest(field=field), self.assertRaises(ValueError):
                gate.check_timeline(boston, [{**trace[0], field: bad}, *trace[1:]])
        with self.assertRaises(ValueError):
            gate.check_timeline(boston, trace[1:])
        self.assertEqual(gate.guide(counts), gate.GUIDE.read_text(encoding="utf-8"))
        review = (gate.ROOT / "docs/competition-review.md").read_text(encoding="utf-8")
        gate.check_review(counts, review)
        from tools import judge_rehearsal
        questions = judge_rehearsal.SOURCE.read_text(encoding="utf-8")
        for field in ("reader", "rule", "reader_all", "rule_all", "alerts", "versions"):
            altered = {**counts, "numbers": {**counts["numbers"], field: 9999}}
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "rehearsal claim"):
                judge_rehearsal.verify(questions, altered)
        for snippet in ("12,348 Boston alerts", "47 of 52", "14 eligible passages", "11 searched",
                        "14 seconds later", "12 holds", "34 links"):
            bad = questions.replace(snippet, "stale")
            with self.subTest(snippet=snippet), self.assertRaisesRegex(ValueError, "rehearsal claim"):
                judge_rehearsal.verify(bad, counts)
        for phrase in ("34 links", "19,544", "@flydotio", "08:59 in Sweden", gate.FORM, "4,246", "14 seconds later"):
            with self.subTest(phrase=phrase), self.assertRaises(ValueError):
                gate.check_review(counts, review.replace(phrase, "stale"))
        with self.assertRaises(ValueError):
            gate.check_review({**counts, "clock": {**c, "quiet60": 9999}}, review)
        for key in ("clear", "previous_extra", "extra"):
            with self.assertRaises(ValueError):
                gate.check_review({**counts, key: 8}, review)
        readme, operators, volunteer = [(gate.ROOT / p).read_text(encoding="utf-8") for p in
                                       ("README.md", "docs/operator-panel.md", "docs/volunteer.md")]
        gate.verify_copy(counts, readme, operators, volunteer)
        for value in ("demo/#minute", "demo/#shortlist", "numbers find 6", "keywords find 8", "place names find all 9",
                      "34 links", "26 earlier notices", "docs/editor-value.md", "exactly the same pairs",
                      "docs/between-checks.md", "14 seconds later", "watch_rehearsal.py --practice"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                gate.verify_copy(counts, readme.replace(value, "stale"), operators, volunteer)
        for key in ("boston", "reminders", "drafts", "search", "languages", "speed"):
            target = gate.SITE + "verify/#" + key
            with self.subTest(page=key):
                self.assertIn(target, gate.guide(counts))
                with self.assertRaises(ValueError):
                    gate.verify_copy(counts, readme.replace(target, "broken"), operators, volunteer)
        for key in ("ids", "clock", "stale", "expiry", "edit"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                gate.verify_copy({**counts, "clock": {**c, key: 9999}}, readme, operators, volunteer)
        for key in ("clocks", "changes", "rejected", "persisted"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                gate.verify_copy({**counts, "marks": {**counts["marks"], key: 99}}, readme, operators, volunteer)
        for key in ("pine", "word", "answerable", "flagged", "events", "views"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                gate.verify_copy({**counts, "briefing": {**b, key: 9999}}, readme, operators, volunteer)
        for key in ("first", "passages", "panel", "exercises", "busan", "hourly", "hits", "earlier",
                    "copy_revisions", "retained_links", "full_warnings", "body_warnings",
                    "board_rows", "board_changed", "board_stopped", "shift_flagged", "shift_notes", "shift_routes",
                    "holds", "rechecks", "retries"):
            with self.assertRaises(ValueError, msg=key):
                gate.verify_copy({**counts, key: "9999"}, readme, operators, volunteer)
        with self.assertRaises(ValueError):
            gate.evidence(html, trace[:-1], panel)
        lists = gate.block(html, "shortlistAudit")
        raw = json.dumps(lists, separators=(",", ":"))
        lists["totals"]["keyword"]["found"] += 1
        with self.assertRaisesRegex(ValueError, "number and keyword comparison"):
            gate.evidence(html.replace(raw, json.dumps(lists)), trace, panel)
        story = gate.block(html, "minuteAudit")
        raw = json.dumps(story, separators=(",", ":"))
        story["boundary"][1]["checked"] = True
        with self.assertRaisesRegex(ValueError, "one-minute review"):
            gate.evidence(html.replace(raw, json.dumps(story)), trace, panel)
        timing = gate.block(html, "clockAudit")
        raw = json.dumps(timing, separators=(",", ":"))
        timing["periods"]["2025"]["clock"] += 1
        with self.assertRaisesRegex(ValueError, "Timing display"):
            gate.evidence(html.replace(raw, json.dumps(timing)), trace, panel)
        with self.assertRaises(ValueError):
            gate.check_draft("Demo pending")

    def test_draft_checks_the_copyable_fields_not_other_notes(self):
        sample = f"""## Entry details
- **Agent** · Detour Loop
- **Connector** · Pinecone via Sprites
- **Code** · [Source]({gate.REPO})
- **Demo** · [Tour]({gate.ENTRY_DEMO})
- **Public announcement URL** · Pending separate approval

## Description for the form
{gate.DESCRIPTION}

## Optional judge note
The Boston replay pairs historical alerts with a fictional draft. When you reach “Advance one second”, see why the review reopens over three hours before the first edit. Choose “Verify counts” to check the result across 12,348 alerts. Compared with keeping every deadline, Detour Loop kept all 885 due checks and avoided 358 obsolete reminders.

## Proposed announcement
> Detour Loop @flydotio {gate.ENTRY_DEMO}

## Notes
{gate.REPO} {gate.SITE}demo/ @flydotio {gate.DESCRIPTION} {gate.FORM} {gate.RULES}
11:59 Pacific, 08:59 in Sweden. Savings unmeasured.
"""
        fields = gate.check_draft(sample)
        from tools import submission_packet
        self.assertEqual(list(fields), ["Agent", "Description", "Connector", "Code", "Demo", "Judge note", "Announcement"])
        preview = submission_packet.preview(fields)
        self.assertIn('href="' + gate.ENTRY_DEMO + '"', preview)
        self.assertIn('href="' + gate.REPO + '"', preview)
        self.assertIn(gate.DESCRIPTION, preview)
        self.assertIn(fields["Judge note"], preview)
        self.assertNotRegex(preview, r"<form|<script|<input|@flydotio|docs.google.com|Submission-judge|data-id=")
        self.assertNotIn(fields["Announcement"], preview)
        page = submission_packet.build(sample.replace("fictional draft.", "fictional draft. <b>check</b>"))
        self.assertIn("&lt;b&gt;check&lt;/b&gt;", page)
        self.assertEqual(page.count('data-id="field'), 7)
        self.assertIn('href="Entry-preview.html"', page)
        self.assertIn('id="postSlot"', page)
        self.assertLess(page.index('id="postSlot"'), page.index('data-field="Judge note"'))
        self.assertLess(page.index('data-field="Judge note"'), page.index('data-field="Announcement"'))
        self.assertNotIn("<form", page)
        self.assertIn("connect-src 'none'", page)
        self.assertNotIn("@FIELDS@", page)
        self.assertIn(gate.REPO + "/blob/main/docs/search-recovery.md", page)
        self.assertIn(gate.REPO + "/blob/main/docs/review-clock.md", page)
        self.assertIn(gate.REPO + "/blob/main/docs/interchange.md", page)
        self.assertIn('href="' + gate.SITE + 'demo/#timing"', page)
        self.assertIn('href="' + gate.SITE + 'demo/#minute"', page)
        self.assertIn('href="Detour-Loop-showcase.html#minute"', page)
        self.assertIn('href="Judge-rehearsal.html"', page)
        self.assertIn('href="Detour-Loop-showcase.html#timing"', page)
        self.assertIn('href="../docs/review-clock.svg"', page)
        self.assertIn("What if search fails?", page)
        self.assertIn('href="Editor-briefing.html"', page)
        self.assertIn('href="Verify-detour.html#search"', page)
        self.assertIn('href="Detour-Loop-showcase.html#shortlist"', page)
        self.assertIn('href="' + gate.SITE + 'demo/#shortlist"', page)
        self.assertIn('href="' + gate.SITE + 'briefing/"', page)
        self.assertNotIn('@BRIEFING@', page)
        self.assertNotIn("@CUES@", page)
        self.assertIn('href="#practice"', page)
        self.assertIn('id="rehearse"', page)
        self.assertIn('id="reset"', page)
        self.assertIn('id="cue" aria-live="polite"', page)
        self.assertEqual(fields["Demo"], gate.SITE + "demo/#minute")
        self.assertEqual(fields["Announcement"], "Detour Loop @flydotio " + fields["Demo"])
        for old, replacement in (("](https://github.com/", "](https://example.org/"),
                                 ("[Tour](" + fields["Demo"], "[Tour](" + gate.SITE + "review/"),
                                 ("@flydotio", "@elsewhere"), ("@flydotio", "@flydotio" + " " * 280),
                                 ("@flydotio " + fields["Demo"], "@flydotio " + gate.SITE),
                                 ("Pinecone via Sprites", "Other"), ("12,348", "123,480"),
                                 ("fictional draft", "live draft"), ("Advance one second", "Wait for updates"),
                                 ("Verify counts", "Check the last screen"),
                                 ("first edit", "repair"), ("three hours", "three days"),
                                 ("885", "8850"), ("358", "1,358"), ("kept all", "lost"),
                                 ("keeping every deadline", "waiting for updates"),
                                 ("obsolete reminders", "hours saved"),
                                 ("fictional draft.", "fictional draft. 95% precision."),
                                 ("#minute", "#timing"), ("#minute", ""),
                                 ("Pending separate approval", "Posted elsewhere"),
                                 ("## Proposed announcement", "## Entry details"),
                                 (gate.DESCRIPTION, gate.DESCRIPTION + " Claim.")):
            with self.subTest(field=old[:40]), self.assertRaises(ValueError):
                gate.check_draft(sample.replace(old, replacement, 1))

    def test_speaking_cues_follow_the_demo_with_room_to_click(self):
        from tools import submission_packet as packet
        story = packet.STORY
        self.assertEqual(story[0][0], 0)
        self.assertEqual(story[-1][:2], (60, "Minute complete"))
        self.assertEqual([action for _, action, _ in story[:-1]],
                         ["Compare with Detour Loop", "Mark reviewed at 05:05",
                          "Advance one second", "See the 10:15 update", "Verify counts"])
        table = packet.spoken_table()
        for (start, action, line), (end, *_) in zip(story, story[1:]):
            # Budget two words per second plus a second to click. Read the number out loud.
            spoken = line.replace("358", "three hundred and fifty eight")
            self.assertLessEqual(len(spoken.split()), (end - start - 1) * 2)
            self.assertIn(f"{start}–{end} s | {action} | “{line}”", table)

    def test_known_reading_gap_with_different_digit_lengths(self):
        # Post-hoc diagnostic for the frozen release. Never count as field accuracy.
        for first, second in (("07","12"), ("263","948"), ("5111","3524")):
            passage = f"Use elevators {first} (north platform) or {second} (south platform)."
            forms = [passage, passage.replace(" (north platform)", ""),
                     passage.replace("or ", "or elevator ")]
            for version, expected in zip(forms, [{first}, {first,second}, {first,second}], strict=True):
                self.assertEqual(reader_coverage.candidates(version), expected)
                self.assertEqual(set(revision_check.extract(version)["passenger"]), expected)
            self.assertTrue(revision_check.wording_changes(passage, "Use the shuttle.")["prior"])

    def test_one_family_accounts_for_all_missed_recommendations(self):
        rows = change_audit.saved()
        missing = Counter(ref["pattern"] for ref, out in rows
                          if set(ref["expected"]) - set(out["current"]["passenger"]))
        self.assertEqual(list(missing.values()), [3])
        self.assertNotIn("changes-raw57", gate.GUIDE.read_text(encoding="utf-8"))
