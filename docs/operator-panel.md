# Blind review of operator and historical passages

The two questions are whether the text really recommends a given lift and what an editor would do with the instruction. A facilitator can now ask two readers to answer independently using the latest sources before they see any machine reading. No answers, contact details or participant scores ship with the project.

## Set up a private session

Run `python -B tools/operator_panel.py` and open `artifacts/Operator-review.html` offline. Select the local source file for the assigned task. A clean checkout builds the blank form without redistributing the sources.

| Source file retained by the facilitator | Task | Passages |
|---|---|---:|
| `frozen-sources-20261230.json` | [Additional operators and controls](frozen-operators.md) | 12 |
| `relations-field-20261230.json` | [Earlier field check](relations-field.md) | 16 |
| `cabins-20261230.json` | [Salvador public elevator maintenance](cabin-trial.md) | 2 |
| `street-20261230.json` | [Detroit outage and Buffalo contingency guide](street-review.md) | 3 |
| `scope-20261230.json` | [Genoa, Buenos Aires and two controls](scope-plan.md) | 18 |
| `valencia-20261230.json` | [Spanish station access alerts](identity-plan.md) | 3 |
| `lamp-wording.json` | [Historical Boston wording](lamp-wording.md) | 151 |

Start with the first file. Select only a language the reader understands fluently. Boston is a separate, optional assignment. The form checks the selected texts against their digests before showing them. A and B see reversed orders. The 205 records cover 14 languages. There are no live directions.

- On the new Italian sections, keep conditions separate. On Spanish station boards, consider whether an instruction actually recommends a lift. Include the Ukrainian and English controls in their language groups. Do not show participants the linked plans or scored examples before review.
- Use two consenting adults who have not seen the worked answers. Arrange separate sessions and avoid coaching. Each can skip or stop. Never count the builder, automated tests or repeated submissions as independent reviews.
- Record the lifts explicitly directed for use, lifts unavailable at any stated time, whether losing a qualification matters, and the proposed action. Include intermediate steps and conditional alternatives. Keep leading zeros. Join a printed prefix to its ID without spaces. Use `none` for a definite empty set and `?` for uncertainty. The form asks for no personal information.
- In the three Detroit and Buffalo passages, a separate question asks which side the replacement lift is on. Choose the stated side, another location, no replacement or unsure. The original and destination sides can differ. The form clears the selection between passages.
- Save responses outside the checkout, keep reports private and honor withdrawals. Do not send answers to a public page. Use coverage first. Only use the second command after confirming independent participation by the assigned A and B readers. Different random session values alone cannot establish that.

```sh
python -B tools/operator_panel.py --coverage /private/A.json /private/B.json
python -B tools/operator_panel.py --score /private/A.json /private/B.json --independent
```

Coverage reports missing, single and paired readings per language. The private score separates batches and operator categories. It counts agreement, uncertainty and conflict separately for each question. Only matching definite votes define a reference for that question. A missing, disputed or uncertain answer cannot become a negative label. Equipment scores use the two human votes in place of builder labels. Count exact sets, correct, extra, missed and lost links for both readers. No ratio is meaningful without its denominator. The Boston packet has passenger readings only. The other fields still measure agreement. The four field packets score both equipment roles. Detroit and Buffalo are scored separately. The side question counts agreement, conflicts, uncertainty and agreement with the locked interpretation only after independent participation is confirmed. It cannot validate the numbered-lift target. Salvador is a separate municipal result. The earlier 16 passages now use the document retest for the current column. This keeps the two readers consistent with the newer test. The [original first readings](../data/assistance-wayfinding-closure-transfer-first.json) remain available for the earlier reader. The retest is development evidence. Decision totals describe the agreed action. They do not measure changes caused by assistance.

## Other validation

[Compare the frozen readers across all 205 passages](reader-coverage.md) after the independent review. The [timed survey](timed-review.md) is a separate task.

The [six-notice public pilot](volunteer.md) remains separate. Its original standalone comparison remains fixed. Building this blank form also compares the release reader with the original on all six stimuli without loading responses. Identical predictions imply identical outcomes on any unanimous subset. This check by itself contains no human evidence.

With local sources available, run `node tools/field_browser.cjs --operators` using the [browser setup](verification.md). The rehearsal checks the original files, changed-text rejection, required fields, skipping, export contents and offline operation. Its scripted answers are discarded.
