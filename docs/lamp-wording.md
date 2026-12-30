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

## First result

[Labels in Git before prediction](https://github.com/SaiManas2106/detour-loop/commit/d2d83ad) · [First readings](../data/relations/lamp-readings.json) · [Recount](../tools/lamp_audit.py)

| Unit of evaluation | Passages | Correct links | Extra | Missed | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| All locked descriptions | 151 | 124 | 0 | 0 | 100% | 100% |
| First per masked heading and body | 145 | 118 | 0 | 0 | 100% | 100% |
| First per masked body | 138 | 112 | 0 | 0 | 100% | 100% |

Both readers gave these results. Both flagged the self-reference in alert 1047709. The 95% sample target passed with no lost links, including the two template checks. There was no improvement on the original Boston text. Similar phrases can remain after this screen. A one-sided [exact binomial limit](https://itl.nist.gov/div898/software/dataplot/refman2/auxillar/exacbici.htm) would give 97.61% for 124 independent successes. Links share notices and an operator here, so this is a mathematical illustration only. It cannot provide a 95% lower bound across networks.

## Format sensitivity after scoring

On seeing the original results, we ran four [controlled transformations](../tools/lamp_formats.py) without any model changes. Exclude unchanged strings in each row. These tests contain no additional source notices. The [first outputs](../data/relations/lamp-formats.json) preserve every error.

| Format | Changed texts | Earlier correct / extra / missed | Frozen document reader | Frozen precision | Frozen recall |
|---|---:|---|---|---:|---:|
| One line | 151 | 121 / 4 / 3 | 121 / 4 / 3 | 96.80% | 97.58% |
| Wrapped at 58 characters | 151 | 111 / 11 / 13 | 111 / 11 / 13 | 90.98% | 89.52% |
| Full-width digits | 148 | 124 / 0 / 0 | 124 / 0 / 0 | 100% | 100% |
| Single three-digit ID before noun | 141 | 124 / 5 / 0 | 124 / 3 / 0 | 97.64% | 100% |

The input layer treats many line endings as hard boundaries. A soft wrap can detach a lift from a closure or an instruction. This 58-column exercise is now a development case. Any change must also be compared on the originals, keep offsets and respect tables, list boundaries, private headings and paragraph breaks. For a separate width test, fix 37, 71 and 94 columns on the earlier [196 labeled Boston descriptions](boston-study.md) before trying a repair. Include the heading, newline and description. Report every width, the original inputs and any lost links. The layouts will be untested. The historical examples remain familiar.

The [width results](reflow.md) show how the next input layer handles soft wraps. They preserve the first comparisons above.

## Reproduction

Run `python -B tools/lamp_audit.py` and `python -B tools/lamp_formats.py` to check the stored results. For local inference, use `python -B tools/lamp_wording.py PATH_TO_PARQUET` on the same snapshot with DuckDB installed, then add `--captures artifacts` to both checks. The selection script writes the local file only if absent. Later snapshots can differ. The public repository contains only references, digests and outputs for these cases. No provider is called.
