# Two independent readings of the same evidence

The six English notices in the [public pilot](volunteer.md) test a simpler question. This separate, private form covers **268 passages in 13 languages** from sixteen later rounds. It compares instructions, unavailable lifts, access conditions and an editorial decision. No responses or source text are embedded in the blank form.

## Facilitator

1. Run `python -B tools/field_panel.py` and open `artifacts/Field-review.html` in a recent browser. The form works offline. On the study laptop, select the original files below from `artifacts` together or select one round at a time. These private captures are excluded from GitHub. A fresh clone can build the blank form and run tests. It cannot supply the private evidence.
   - `multilingual-field-20261229.json`
   - `linked-field-20261229.json`
   - `actions-field-20261229.json`
   - `advice-field-20261229.json`
   - `cues-field-20261229.json`
   - `nordic-field-20261229.json`
   - `priority-field-20261229.json`
   - `travel-field-20261229.json`
   - `works-field-20261230.json`
   - `dated-field-20261230.json`
   - `banks-field-20261230.json`
   - `sections-field-20261230.json`
   - `ranges-field-20261230.json`
   - `assignments-field-20261230.json`
   - `phases-field-20261230.json`
   - `rotation-field-20261230.json`
2. Use up to 32 distinct IDs per answer. Include a lift in the closure column if the passage explicitly restricts that unit during any of the stated periods. For a printed range, enter the two endpoints only. Never assume that all units stop at the same time. A lift can appear in both columns if the roles apply to different dates. The review counts printed IDs only. Use the decision field to flag unresolved timing. Use two different consenting adults fluent in the same language. Neither should have built this tool, prepared labels or seen the other person's choices. Let each read alone. Use position A in one session and B in a fresh session with the same files and language. The second order is reversed. The form checks the selected text against its registered fingerprint. If it differs, do not substitute a current webpage or a translation.
3. Readers may skip any passage, select uncertainty per question or close without saving. Collect only the two exported files privately. No names, chat handles, source text or free-form notes are requested. The session value is random. The files are pseudonymous. Keep them out of the public desk and repository.
4. Put the files in the ignored private directory. With one or two returned files, check language coverage without viewing choices. This counts unreviewed, singly reviewed and paired versions in the whole catalog. It works before confirming independence.

```text
python -B tools/field_panel.py --coverage private-reviews/detour-field-A.json
python -B tools/field_panel.py --coverage private-reviews/detour-field-A.json private-reviews/detour-field-B.json
```

5. Run the paired comparison only after confirming that two different people worked independently.

```text
python -B tools/field_panel.py --score private-reviews/detour-field-A.json private-reviews/detour-field-B.json --independent
```

A different slot or random session cannot prove independence. Do not use the confirmation flag for rehearsals, unknown provenance, copied responses or repeated attempts. The scorer rejects repeated keys, duplicate session values, unknown source versions and unexpected fields.

## Interpretation

- **Coverage.** For each represented round, the denominator includes every eligible passage across its languages. Report how many received both readings, only one or neither. With a single-language pair, missing languages remain unassessed.
- **Agreement.** Count matching answers, conflicts and uncertainty separately for each question. Only non-uncertain agreement on the same passage is scored. ID lists must match as sets with printed zeros preserved. Do not silently drop disputed items from the coverage report.
- **First readers.** Compare both frozen versions from that round against agreement. Exact counts refer to whole answers. For agreed answers, `only_current` counts corrections and `only_before` counts reversals. `both_exact` and `neither_exact` show shared successes and misses. Zero counts may be absent. Keep gains and reversals visible even if the net change is zero. Missed and extra IDs count individual units. Condition misses and extra holds count passages. The condition proxy uses the frozen hold under the project's original list. The final editorial choice is summarized independently. It has no automatic correctness score.
- **Scope.** Exclude overlapping panels from any pooled totals. Show each language and publisher mix with results. Two people agreeing is a preliminary reference, never proof that a route is accessible. Seek a separate judgment for disputes and preserve both first readings.

## Focused Norwegian session

Use the following commands for a fixed twelve-passage assignment. Build the form, open `artifacts/Field-NO.html` on the study laptop and supply only `priority-field-20261229.json`. Both volunteers should read Norwegian fluently and understand the English questions. Give each a fresh session. The first session uses A, the second B. Do not share the answer key, the results page or the demo beforehand. Keep any exports in the ignored `private-reviews` directory. Only use the last command after confirming independent participation by two different people.

```text
python -B tools/field_panel.py --norwegian
python -B tools/field_panel.py --norwegian --coverage private-reviews/detour-field-A.json private-reviews/detour-field-B.json
python -B tools/field_panel.py --norwegian --score private-reviews/detour-field-A.json private-reviews/detour-field-B.json --independent
```

The narrower form accepts just these 12 source versions. For the [later route test](travel-results.md), use the general form with only `travel-field-20261229.json` and omit `--norwegian`. That separate round has 11 passages. A missing, disputed or uncertain answer is never a negative. Report coverage against all 12, then agreement and the number of positive conditions agreed on. If no pair agrees on a definite condition the scorer omits the queue result.

For rounds with both prompt recordings, `referrals` compares the two queues using **only the independent readers’ agreed answers** as the reference. It counts holds separately from optional prompts. For each policy report useful and unnecessary prompts, instructions reached and missed, and any unnecessary holds. Display `lost` and `gained` separately. If a reader pair identifies a useful instruction removed by the filter, log a regression even if the project label calls it a description. Resolve disagreements independently before making a claim. A pair is a pilot. The unrelated six-notice English test cannot supply these judgments.

For a local software check after generating both forms, run `node tools/field_browser.cjs` with the original captures, Node Playwright and Chrome as configured for the desk. It checks every language, rejects changed material, tests skips and discards its temporary files. Scripted interactions do not count as participants.

## Retrospective machine comparison · December 30

The [reader at 49792ae](https://github.com/SaiManas2106/detour-loop/commit/49792ae) is frozen for this comparison. The question is whether its behavior has changed on the existing multilingual catalog. Those passages are already familiar to the project. This is separate from the independent reader exercise and cannot estimate performance on new operators.

- Include every entry in the existing catalog. Keep one passage per recorded fingerprint across the 16 rounds. Preserve the language, round, source type, publisher and AI-assisted project labels. Do not equate 268 passages with 268 transit operators or infer a country from a language.
- Compare each round’s saved `current` reading with a fresh run of the same frozen reader on all private originals. Validate raw and normalized fingerprints first. The earlier versions differ between rounds. This is a regression audit, not a head-to-head trial against one baseline.
- Use the three existing `field_panel.prediction` definitions. Compare the exact set of passenger IDs, the exact set of restricted IDs and whether an access condition was flagged. Report newly correct and newly incorrect fields separately. Count positives, misses and extra flags so empty lists cannot mask poor coverage. Report unchanged errors as well. Show operator outages separately and preserve the direct, indexed and reprinted source distinctions.
- No changes to the reader, reference labels or inclusion rules on the basis of these results. Publish only structured predictions, public source metadata and counts. Keep private captures, participation records and volunteer answers out of the export.
