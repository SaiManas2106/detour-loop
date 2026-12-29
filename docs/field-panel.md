# Two independent readings of the same evidence

The six English notices in the [public pilot](volunteer.md) test a simpler question. This separate, private form covers **40 passages in 10 languages** from three later rounds. It compares instructions, unavailable lifts, access conditions and an editorial decision. No responses or source text are embedded in the blank form.

## Facilitator

1. Run `python -B tools/field_panel.py` and open `artifacts/Field-review.html` in a recent browser. The form works offline. On the study laptop, select the original files below from `artifacts` together or select one round at a time. These private captures are excluded from GitHub. A fresh clone can build the blank form and run tests. It cannot supply the private evidence.
   - `multilingual-field-20261229.json`
   - `linked-field-20261229.json`
   - `actions-field-20261229.json`
2. Use two different consenting adults fluent in the same language. Neither should have built this tool, prepared labels or seen the other person's choices. Let each read alone. Use position A in one session and B in a fresh session with the same files and language. The second order is reversed. The form checks the selected text against its registered fingerprint. If it differs, do not substitute a current webpage or a translation.
3. Readers may skip any passage, select uncertainty per question or close without saving. Collect only the two exported files privately. No names, chat handles, source text or free-form notes are requested. The session value is random. The files are pseudonymous. Keep them out of the public desk and repository.
4. Only after confirming separate, independent sessions, place the files in an ignored private directory and run the paired comparison.

```text
python -B tools/field_panel.py --score private-reviews/detour-field-A.json private-reviews/detour-field-B.json --independent
```

A different slot or random session cannot prove independence. Do not use the confirmation flag for rehearsals, unknown provenance, copied responses or repeated attempts. The scorer rejects repeated keys, duplicate session values, unknown source versions and unexpected fields.

## Interpretation

- **Coverage.** For each represented round, the denominator includes every eligible passage across its languages. Report how many received both readings, only one or neither. With a single-language pair, missing languages remain unassessed.
- **Agreement.** Count matching answers, conflicts and uncertainty separately for each question. Only non-uncertain agreement on the same passage is scored. ID lists must match as sets with printed zeros preserved. Do not silently drop disputed items from the coverage report.
- **First readers.** Compare both frozen versions from that round against agreement. Exact counts refer to whole answers. Missed and extra IDs count individual units. Condition misses and extra holds count passages. The condition proxy uses the frozen hold under the project's original list. The final editorial choice is summarized independently. It has no automatic correctness score.
- **Scope.** Exclude overlapping panels from any pooled totals. Show each language and publisher mix with results. Two people agreeing is a preliminary reference, never proof that a route is accessible. Seek a separate judgment for disputes and preserve both first readings.

For a local software check after generating the form, run `node tools/field_browser.cjs` with the original captures, Node Playwright and Chrome as configured for the desk. It checks every language, rejects changed material, tests skips and discards its temporary files. Scripted interactions do not count as participants.
