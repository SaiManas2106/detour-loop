# A private check with a human reader

**Status as of December 28, 2026** · Ready for volunteer testing. No participants, adoption claims or time savings. The automated test drives the UI with known answers and discards both downloads. Never pool scripted runs with sessions from people.

## Question

When a person reads an elevator notice, do editable suggestions help them identify the other lifts it recommends? This test isolates the reading step. It cannot measure operational safety, full-bulletin review time, user demand or whether any route is accessible.

## Run one session

1. Build with `python -B tools/editor_trial.py`. Open `artifacts/Editor-check.html` locally. No server, personal details, account or Internet access needed. The separate Chrome automation is `node tools/check_trial.cjs` with the same prerequisites as the [desk test](../README.md).
2. Ask a willing reader who has not seen the examples. Explain the task and ask permission before retaining a download. They can stop by closing the tab. Do not recruit anyone without the project owner's approval.
3. Alternate forms A and B across readers. Each person should see just one form once. Let the reader read the example before pressing Begin. Avoid coaching, disclosing labels or showing the product tour beforehand.
4. Ask them to answer as accurately as possible at a comfortable pace. Accept multiple IDs, an explicit empty answer or uncertainty. When they finish, ask which wording was confusing and whether a suggestion changed their mind. Do not collect names, contact details or private travel histories.
5. The results page shows all reference answers. A disputed label stays flagged for independent review. Preserve the original score and record any adjudication separately. Keep results private and use only with permission.

## Design fixed before human results

The [builder](../tools/editor_trial.py) verifies the frozen [80-message evaluation](../data/passenger-eval.json), excludes the worked example ride-048, and takes four messages in each difficulty and positive/negative stratum. Selection sorts by SHA-256 of `desk-1|` plus case ID, without using prediction correctness. Each form contains two of each stratum per condition in a fixed sequence. The second form reverses which messages have assistance. Both run locally on the identical 16 invented texts. Answers are embedded, so this is unsuitable for a secure exam.

Assistance means an editable list of IDs computed using the frozen reader. Empty suggestions are explicitly labeled. Controls start blank. Both offer No other lift and Unsure. The exercise measures the combined effect of seeing and editing a suggestion, including any reduction in typing. It does not isolate a language model effect.

## Interpretation

The current reader matches all 16 reference sets before any human checks them. This exercise can test effort and typing mistakes under correct suggestions. It cannot measure whether people detect an incorrect suggestion. Test that separately with fresh, independently adjudicated material containing real reader errors, with participants informed that some suggestions may be wrong. Keep those results separate from the [blind review](human-review.md).

- **Primary** · Compare exact ID sets per reader, eight per condition. Count uncertainty as a non-match and report it separately. Inspect omitted recommendations, added lifts and incorrect suggestions accepted without correction. Accuracy matters more than speed.
- **Secondary** · Report the median elapsed time per condition and the count excluded for hidden-tab interruptions. Timing runs from rendering each prompt through answer confirmation, including corrections. Pauses between items are excluded. Other interruptions may still affect timing.
- **Before making a claim** · Report the number of people, form allocation, prior familiarity, differences per reader, ambiguous labels and all disagreements. Look for an accuracy gain or comparable accuracy with less effort across both form orders. A single session or small convenience sample is exploratory. Independent human reference labels on fresh bulletins would be needed for a stronger test.
- The exercise contains only synthetic English. A volunteer exercise says nothing about a specific agency, team or person. A real editorial pilot would also need version changes, open-ended times and full draft decisions.
