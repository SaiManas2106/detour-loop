"""Scripted fixtures only. No human performance data."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import human_review as review


class HumanReview(unittest.TestCase):
    def test_solo_requires_completion_and_keeps_unsure_out_of_both_scores(self):
        data = review.packet(whole=True)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "scripted.json"
            rows = [[c["id"], None] for c in data["cases"]]
            def save(items):
                path.write_text(json.dumps(dict(schema=data["schema"], batch=data["batch"], answers=items)))
            save(rows[:-1])
            with self.assertRaises(ValueError):
                review.pilot(path, whole=True)
            save(rows)
            self.assertIsNone(review.pilot(path, whole=True)["reader_resolved_only"]["precision"])
            next(r for r in rows if r[0] == "657362")[1] = []
            save(rows)
            scores = review.pilot(path, whole=True)
            self.assertEqual(scores["unsure"], 56)
            self.assertEqual(scores["previous_resolved_only"]["fp"], 1)
            self.assertEqual(scores["reader_resolved_only"]["fp"], 0)
            self.assertEqual(scores["reader_resolved_only"]["scored"], 1)
            with self.assertRaises(ValueError):
                review.pilot(path)

    def test_whole_only_public_text_no_source_and_separate_batch(self):
        data = review.packet(whole=True)
        self.assertEqual(len(data["cases"]), 57)
        self.assertEqual(data["batch"], "26b8dd220566ac33604eff54b37d56c217417e7f78aabaed68a6a34ad410667b")
        rendered = review.render(data)
        payload = json.loads(rendered.split('type="application/json">')[1].split("</script>")[0])
        self.assertEqual(set(payload), {"batch", "schema", "cases"})
        originals = json.loads((review.ROOT / "data" / "real-whole.json").read_bytes())
        texts = {row["id"]: row["text"] for row in originals}
        for case in payload["cases"]:
            self.assertEqual(set(case), {"id", "date", "text", "source"})
            self.assertIsNone(case["source"])
            self.assertEqual(case["text"], texts[case["id"]])
        with TemporaryDirectory() as tmp:
            a, b, sheet = [Path(tmp) / s for s in ("a.json", "b.json", "sheet.json")]
            example = data["cases"][0]
            submission = dict(schema=data["schema"], batch=data["batch"], answers=[[example["id"], []]])
            for path in (a, b):
                path.write_text(json.dumps(submission))
            with self.assertRaises(ValueError):
                review.compare(a, b)
            form = review.compare(a, b, whole=True, worksheet=True)
            sheet.write_text(json.dumps(dict(form, confirmed=True)))
            with patch("language.references", return_value=[]) as reader:
                report = review.compare(a, b, whole=True, adjudication=sheet)
                self.assertEqual(reader.call_count, 2)
                reader.assert_called_with(example["text"], "")
                self.assertEqual(reader.call_args_list[0].args[:2], (example["text"], ""))
            self.assertEqual(report["total"], 57)
            self.assertEqual(report["reader_resolved_only"]["scored"], 1)

    def test_blind_repeatable_build(self):
        data = review.packet()
        self.assertEqual(len(data["cases"]), 215)
        self.assertEqual(data["batch"], "31ab73fc32354fe9149893b769aa7b77ea183d85c1cc39738c6f29a589237728")
        for case in data["cases"]:
            self.assertEqual(set(case), {"id", "date", "text", "source"})
        data["cases"][0]["text"] = "</script><img src=x>"
        page = review.render(data)
        self.assertNotIn("<img", page)
        self.assertIn("connect-src 'none'", page)
        self.assertNotRegex(page, "innerHTML|localStorage|sessionStorage|fetch\\(")
        payload = page.split('type="application/json">')[1].split("</script>")[0]
        self.assertEqual(json.loads(payload), data)

    def test_invalid_ids_and_repeated_cases(self):
        for bad in [["12"], ["3", "3"], ["1a"], ["１２３"], [True], [4], "1", [[]]]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                review.answers([["a", bad]], {"a": "12"})
        for rows in [[["a", []], ["a", None]], [["b", None]], [1]]:
            with self.assertRaises(ValueError):
                review.answers(rows, {"a": "12"})

    def test_scripted_comparison_and_confirmation(self):
        data = dict(schema="script", batch="demo")
        cases = [dict(id=str(n), source="12", text="Use elevator 025.") for n in range(6)]
        with TemporaryDirectory() as tmp, patch.object(review, "packet", return_value=dict(data, cases=cases)):
            a, b, form = [Path(tmp) / (s + ".json") for s in ("a", "b", "form")]
            def save(path, values):
                rows = [[str(i), v] for i, v in enumerate(values)]
                path.write_text(json.dumps(dict(data, answers=rows)), encoding="utf-8")
            save(a, [["025", "3"], [], None, ["4"], None, []])
            save(b, [["3", "025"], [], None, [], ["025"]])
            stats = review.compare(a, b)
            self.assertEqual(stats["agreement"], 2 / 3)
            self.assertEqual(stats["omitted_b"], ["5"])
            self.assertEqual(stats["unresolved"], ["2", "3", "4", "5"])
            self.assertNotIn("reader_resolved_only", stats)
            sheet = review.compare(a, b, worksheet=True)
            form.write_text(json.dumps(sheet))
            with self.assertRaises(ValueError):
                review.compare(a, b, adjudication=form)
            sheet["confirmed"] = True
            sheet["decisions"] = [["2", None], ["3", []], ["4", ["025"]]]
            form.write_text(json.dumps(sheet))
            result = review.compare(a, b, adjudication=form)
            self.assertEqual(result["unresolved"], ["2", "5"])
            self.assertEqual(result["reader_resolved_only"], dict(scored=4, exact=1, tp=2, fp=2, fn=1,
                                                                  precision=.5, recall=2 / 3))
            sheet["decisions"].append(["1", []])
            form.write_text(json.dumps(sheet))
            with self.assertRaises(ValueError):
                review.compare(a, b, adjudication=form)
            save(a, [])
            with self.assertRaises(ValueError):
                review.compare(a, b, adjudication=form)
            self.assertIsNone(review.compare(a, b)["agreement"])
            with self.assertRaises(ValueError):
                review.compare(a, a)
            b.write_text('{"batch":"wrong"}')
            with self.assertRaises(ValueError):
                review.compare(a, b)
