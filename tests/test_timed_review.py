"""These are simulated inputs only. Never include a volunteer code here."""
import hashlib
import unittest

from tools import timed_review as trial


def block(n):
    encoded = ""
    for _ in range(9):
        n, k = divmod(n, 36)
        encoded = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"[k] + encoded
    return encoded


def code(form, fields):
    body = "-".join(["TR1", form, *map(block, fields)])
    return f"{body}-{trial.checksum(body):03d}"


class ReviewTimingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = trial.locked()

    def perfect(self, form, pair_ms=2000):
        fields = []
        for i, (_, key) in enumerate(self.tasks):
            assisted = trial.study.arm(form, i) == "pair"
            ms = pair_ms if assisted else 4000
            bits = sum(1 << n for n in key) if key else 8192
            fields.append(ms * 32768 + 4096 * assisted + bits)
        return code(form, fields)

    def test_scoring_needs_private_verification_and_both_forms(self):
        items = trial.read_codes([self.perfect("A")], self.tasks)
        self.assertEqual(trial.report([], self.tasks)["received"], 0)
        self.assertNotIn("totals", trial.report(items, self.tasks))
        self.assertIsNone(trial.report(items, self.tasks, verified=True)["paired"])

    def test_revision_only_changes_intro_and_version(self):
        html = trial.page(self.tasks).encode()
        start = html.index(b"<h1>Do suggestions help")
        end = html.index(b'<p class="hint">Choose a time')
        # Compare with the deployed TR1 page at 70c3f7b7. Keep task content,
        # conditions, privacy, consent, clock, randomization and renderer intact.
        self.assertEqual(hashlib.sha256(html[:start]).hexdigest(),
                         "e73c278777d9977fa1e7299319053ca5177c9f65edd792aa0d4bfb83cf13bcc3")
        self.assertEqual(html.count(b"TR2"), 1)
        self.assertEqual(hashlib.sha256(html[end:].replace(b"TR2", b"TR1")).hexdigest(),
                         "35b83fc6151f443bbeb2eb9ced65117aef10e63f1d2107bb1d8d48b8822f6879")

    def test_old_forms_work_but_introductions_cannot_be_pooled(self):
        old = [self.perfect(form) for form in "AB"]
        bodies = ["TR2" + code[3:-4] for code in old]
        new = [f"{b}-{trial.checksum(b):03d}" for b in bodies]
        results = []
        for label, inputs in (("TR1", old), ("TR2", new)):
            records = trial.read_codes(inputs, self.tasks)
            report = trial.report(records, self.tasks, verified=True)
            self.assertEqual(report.pop("introduction"), label)
            results.append(report)
        self.assertEqual(*results)
        with self.assertRaises(ValueError):
            trial.read_codes([old[0], new[1]], self.tasks)
        with self.assertRaises(ValueError):
            trial.decode("TR2" + old[0][3:], self.tasks)
        for verified in (False, True):
            mixed = [trial.decode(old[0], self.tasks), trial.decode(new[1], self.tasks)]
            with self.assertRaises(ValueError):
                trial.report(mixed, self.tasks, verified=verified)

    def test_timings_weight_assignment_medians_equally(self):
        records = trial.read_codes([self.perfect("A"), self.perfect("A", 3000),
                                    self.perfect("B", 6000)], self.tasks)
        result = trial.report(records, self.tasks, verified=True)
        self.assertFalse(result["balanced"])
        self.assertEqual(result["paired"]["ms_per_question_full_minus_assisted"], -250)
        self.assertEqual(result["totals"]["pair"]["verified_exact"], 9)
        self.assertEqual(result["paired"]["readers"]["same_or_slower"], 1)

    def test_guessed_absence_penalizes_fast_result(self):
        records = trial.read_codes([self.perfect("A"), self.perfect("B")], self.tasks)
        records[0]["answers"][2]["opened"] = False
        result = trial.report(records, self.tasks, verified=True)
        self.assertEqual(result["paired"]["readers"]["faster_with_verified_loss"], 1)
        self.assertEqual(result["totals"]["pair"]["ms_per_verified"], 2400)

    def test_uncertainty_keeps_time_and_denominator_undefined(self):
        records = [trial.decode(code(f, [777 * 32768 + 16384] * 6), self.tasks) for f in "AB"]
        result = trial.report(records, self.tasks, verified=True)
        for totals in result["totals"].values():
            self.assertIsNone(totals["ms_per_verified"])
            self.assertEqual(totals["ms"], 777 * 6)
            self.assertEqual(totals["unsure"], 6)

    def test_duplicate_or_corrupt_fails_without_disclosing_response(self):
        good = self.perfect("A")
        for bad in (good, good[:-3] + "999", good[2:], " "):
            with self.assertRaisesRegex(ValueError, "line 2") as exc:
                trial.read_codes([good, bad], self.tasks)
            self.assertNotIn(good, str(exc.exception))

    def test_limits_and_impossible_selections(self):
        for value in (8192, 86400001 * 32768 + 8192, 32768 + 24576, 32768 + 8193,
                      32768 + 4096 + 8192, 32768, 32768 + 4095):
            with self.assertRaises(ValueError):
                trial.decode(code("A", [value] * 6), self.tasks)

    def test_no_submission_or_answer_key(self):
        html = trial.page(self.tasks)
        for text in ("connect-src *", "fetch(", "localStorage", "sessionStorage", '"expected"',
                     "XMLHttpRequest", "sendBeacon", 'data-form=', 'id="download"'):
            self.assertNotIn(text, html)
        self.assertIn("default-src 'none'", html)
        self.assertIn('id="begin" class="cta" disabled', html)
