# Which elevator instructions would become stale?

**Nine out of 32 wording changes altered the list of other recommended lifts.** Carrying the previous list forward would have kept 10 obsolete references and missed one new reference. The English desk and standalone reader both matched all 32 revised lists. This is a historical comparison with AI-assisted labels. It does not measure human mistakes.

At Assembly, a notice for lift 719 first named lifts 716 and 717, then switched to shuttle wording. Notice 427749 at Wellington shows the reverse problem. Its earlier description did not recommend an alternative lift. Its revision recommended 865. Open **Impact → What if we kept the old directions?** to see the before and after times for each affected notice, or inspect [the nine comparisons](../data/revision-examples.json).

## What was held back?

[The plan](updated-text-plan.md) selected every wording change on IDs absent from earlier published examples in the [timing audit](revision-audit.md). The IDs were selected without scoring the text. [Labels and source digests](https://github.com/SaiManas2106/detour-loop/commit/9f71e67) were committed before prediction. A single AI-assisted reading of the source passages set the labels. The evaluator knew the cases and implementation. No independent human adjudication occurred.

The 26 alerts yielded 32 transitions and 59 distinct alert versions, including header-only changes. We compared descriptions, using the heading only for a blank description. A version can appear on both sides of successive transitions. Each version contributes just once to the extraction totals. Each distinct recommended lift ID other than the affected lift contributes once per version. We included sparse and uninformative controls. Unnumbered detours cannot be scored by this measure.

| First reading across the 59 versions | Correct | Extra | Missed | Exact lists |
|---|---:|---:|---:|---:|
| Number following an elevator label | 23 | 2 | 0 | 57/59 |
| Existing English desk | 23 | 0 | 0 | 59/59 |
| Standalone notice reader | 23 | 0 | 0 | 59/59 |

Both readers tied. The comparison with copying refers to the previous *reference label*, isolating the cost of leaving a recommendation unchanged. For the 32 revised versions that baseline found six correct links with ten extras and one miss. In eight changes the revised text dropped every other lift ID. One added a new ID. No conclusion about equipment availability follows.

**Overlap matters.** These 59 versions contain 44 distinct normalized texts. Twenty-three versions match earlier Boston examples after case and whitespace normalization. Removing known text and keeping one example per remaining wording gives 26 passages and only four positive links. Both readers recovered those four with no extras. Number matching added two. Related templates can remain. This is evidence for rechecking Boston drafts. The [unseen-operator target](transit-results.md) stays separate.

Data provided by **MassDOT** through [MBTA LAMP](https://performancedata.mbta.com/). Independent historical study. Run `python -B tools/update_readings.py` to verify version selection and recompute scores from [stored predictions](../data/revision-readings.json). Add `--archive PATH` and DuckDB to reconstruct the texts from the pinned Parquet source, check every digest and rerun the readers. The public study contains source IDs, times, digests and predictions.
