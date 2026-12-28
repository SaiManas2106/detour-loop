# Real notice evaluation

**First result on 215 public Boston notices** · The [frozen reader](https://github.com/SaiManas2106/detour-loop/commit/5513d91e35fd253e9217674f15586c9557f0207a) found 171 of 173 recommendations with zero extra links. It tied the previous release. The precision and recall point targets were met. This comparison provides no evidence of an improvement over the prior version on this population.

| Same 215 notices | Exact | Correct links | Extra | Missed | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| Previous reader | 213 | 171 | 0 | 2 | 100% | 98.84% |
| Literal ID search | 211 | 172 | 3 | 1 | 98.29% | 99.42% |
| Frozen revised reader | 213 | 171 | 0 | 2 | 100% | 98.84% |

At link level the descriptive 95% Wilson intervals are 97.80–100% precision and 95.88–99.68% recall. Language clusters, repeated agencies and AI-assisted labels limit inference. The 93 negative examples included just two for which literal matching suggested a different lift. Performance on difficult distractors remains poorly estimated. A literal matcher caught one more correct link at the cost of three extras.

## What was new

The [protocol](precision-plan.md) was committed before opening any records. The [label snapshot](https://github.com/SaiManas2106/detour-loop/commit/1d4033b7f7aa6b9582263837a61d0844a8b170e6) followed the reader freeze. Only original text and source ID enter the extractor. Per-message scores use sets of unique other IDs. A missed positive counts even if the source is unclear. The result concerns references to other lifts, with no inference about equipment state, conflicts between active notices or passenger safety.

- [2019–22 archive](boston-study.md) · 196 distinct notices, 157 of 159 links, zero extras. The records were withheld from reference-reader development. The larger underlying archive had previously been processed by a separate timing model.
- [December 2026](recent-study.md) · 19 notices outside that forecast study. The reader found all 14 links with zero extras. Nine notices were close to earlier wording. One came from a live API snapshot and reused a known template. Only six used normalized wording absent from the entire pre-December archive. They contained just one positive link.
- Previous synthetic evaluations compared different test sets. The old 80 examples are now regression data. On those same messages the revised rules recovered all 55 targets and removed the 14 false matches. This is a training feedback result, separate from the real-data tie.

## Two misses to inspect

| Alert | Missing lift | What happened |
|---|---|---|
| 333512 | 906 | The phrase about taking a lift down was interpreted as outage status. |
| 336398 | 907 | The notice names the first elevator, then uses a bare number for a later step. |

Two independent AI readings agreed on the sets of recommended IDs for all 215 records. One reviewer flagged ambiguity in a ramp direction in alert 363046. Excluding that case yields 170 of 172 links and zero extras. Human adjudication is still needed. The repetition of Boston language limits claims outside this setting.

## What the subsequent correction changed

The next reader recognizes a downwards journey when the preceding words describe taking a lift. A bare three- to five-digit number can complete a sequence only after an explicit lift direction within the same sentence, followed by a comma, “then” and a travel purpose. Intervening bus, rail and gate cues block this inference. These are narrow English conventions.

The [rerun](../data/refined-results.json) recovered the two previously missed links with no new extra or lost links. All 215 messages matched on this **regression**. That is not an independent 100% accuracy result. To test transfer, keep a separate sample of actual network notices outside the elevator-closure cohort. Report this supplementary test separately, including errors and limited coverage, after the corrected reader is frozen.

## Reproduce

Run `python -B tools/agency_eval.py` for the first score, `python -B tools/agency_eval.py --current` for the rerun and `node tools/check_lab.cjs` for browser parity. Inspect the [frozen predictions and every disagreement](../data/agency-results.json). The older and recent sampling documents give optional source verification commands.

Data provided by **MassDOT** through [MBTA LAMP](https://performancedata.mbta.com/) and the [V3 alerts API](https://api-v3.mbta.com/alerts). Historical English instructions only. No warranty of accuracy or accessibility.
