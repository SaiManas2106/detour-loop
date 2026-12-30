# Numbered passenger links in historical Boston wording

This is a fixed additional test on one familiar operator. No fitting, changes to the reader or changes to the target after this point. The earlier [operator test](relations-field.md) stays separate.

Data provided by MassDOT through the [MBTA LAMP archive](https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet). [Field definitions](https://github.com/mbta/lamp/blob/main/Data_Dictionary.md#lamp_rt_alerts) · [Developer agreement](https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf)

## Protocol

1. Run [the selection script](../tools/lamp_wording.py) with DuckDB on the existing local snapshot. Include elevator closures created from January 2019 through December 27, 2026 UTC, taking the earliest nonblank revision per alert available before the end of that day. Resolve ties by heading, body and facility. Keep the most recent of those first copies for each distinct body. Use the original heading, newline and description.
2. Remove exact bodies seen in common source fields of earlier top-level data files after case and whitespace normalization. Also remove exact raw body and full-text matches against 1,403 earlier fingerprints. The screen retained 151 of 524 descriptions. This is a new annotation exercise. These years have been used for other tasks. Wording, templates and facilities can recur, including near matches.
3. Before prediction, record a reference set for every retained row, even those with no numbers. Count explicit passenger recommendations including conditional and intermediate lifts. Exclude warnings, closures, landmarks without a direction to use that lift and any non-equipment numbers. Count each ID once per passage. AI-assisted original-text review, without consulting predictions. Save digests and labels in Git before either reader runs.
4. Compare the earlier release at 9be7a2d and the frozen document reader. Keep all misses and extra predictions. Report precision, recall and lost correct links. Require at least 95% precision, no lower recall and no formerly correct link lost. Check the first member per masked template by ascending alert ID. No candidate threshold changes, substitutions or drops after scoring. A positive result here only applies to this sample. The operator target still requires numbered alternatives from new agencies.

## Labels before scoring

The [frozen reader](https://github.com/SaiManas2106/detour-loop/commit/959728d) was committed before annotation. The [151 references](../data/relations/lamp-labels.json) include 86 positive passages with 124 passenger links and 65 negative controls. The number-masked test retains 145 heading-and-body patterns. Masking the body alone retains 138. Review used numeric contexts and headings with follow-up checks on ambiguous references. Labels are derived from the source language and require external human review.

Alert 1047709 explicitly directs riders to a lift with the same ID as the one reported unavailable. Count that instruction as written. Check separately whether the reader flags the contradiction. A correctly extracted instruction can still be unsafe to repeat.
