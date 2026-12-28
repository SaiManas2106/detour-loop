# A precision test with recall protection

Baseline frozen at [e9e2389](https://github.com/SaiManas2106/detour-loop/commit/e9e2389a0a8291d571e4c7c5f75e8ec8a13ad41f). The old 80-message set and all previously opened samples are development or regression material from this point forward. Keep their first scores visible. Judge the new reader on independent, unmodified agency wording. Before revealing any new samples, commit the reading rules separately.

## Outcomes and comparison

- For each original notice, compare the set of other lift IDs recommended to a passenger. Count both options and intermediate steps. Exclude self-references, staff or maintenance mentions, landmarks, restrictions, historical directions and conditional reopening. Normalize letter case and separators. Keep prefixes, suffixes and leading zeros.
- Compare on identical records using the previous release, a literal ID matcher and the revised reader. Include zero-link controls. Unresolved positives count as misses. Do not ignore a hard row or treat a request for manual review as a correct automatic result.
- Target at least 95% precision. Recall must be at least 50/55, the prior synthetic recall, and at least the old reader's recall on that same real set. Check the original 55 labeled links for any previously recovered link lost. Report all mismatches. Keep all earlier scored runs reproducible.
- Report source groups separately, exact notices, extra and missed links, controls with false positives, and descriptive 95% Wilson intervals. A zero denominator is unmeasured. Clustered notices and repeated agency language make these intervals optimistic. Never claim a universal 95% rate from a sample point estimate.
- Obtain real archived English alternatives with an independent labeling pass isolated from predictions. Exclude previous extraction samples and duplicate wording. Separate older Boston records that share an underlying archive with the timing model from later or external data. An agency's public data are not an agency validation of our labels. Never infer service status.
- Check browser and Python ID sets and original spans. Replay the archived decisions. Inspect any regression before release. If a target is missed, retain the first result and distinguish all reruns.

## What humans still need to test

The reference labels are AI-assisted. Human review of source labels and a separate controlled reading exercise answer different questions. Do not present usability results as a measure of automatic precision or generalize an exercise to passenger outcomes.
