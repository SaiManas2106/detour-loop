# Which passenger lifts never reached the final suggestion?

[First municipal reading](cabin-trial.md) · [Reader comparison](../tools/reader_coverage.py) · [Candidate IDs by source digest](../data/relations/candidate-audit.json) · [Blind adjudication](operator-panel.md)

An empty suggestion can mean the notice names no lift, the reader missed the number entirely, or it found a number and left it out of the passenger instruction. A transit editor needs the original notice in all three situations.

## Frozen comparison on 205 source passages

We reran both releases on the same inputs and required the archived outputs to match before counting. For each expected passenger ID missing from the final output, check whether the relation extractor or the document binding routine can produce that identifier anywhere in the passage. Probe both independently, including candidate roles that would be rejected. A match can belong to another sentence or role. This diagnostic can locate a gap, but cannot prove why a particular candidate was rejected.

| Evidence | Notices | Correct / expected passenger links | Extra | Missed with ID present in either probe | Missed with ID absent from both |
|---|---:|---:|---:|---:|---:|
| [Valencia station outages](identity-audit.md#a-new-operator-in-spain) | 3 | 0 / 0 | 0 | 0 | 0 |
| [Genoa conditional sections, one event](numbered-validation.md) | 3 | 2 / 2 | 0 | 0 | 0 |
| [Buenos Aires station boards](numbered-validation.md) | 13 | 0 / 0 | 0 | 0 | 0 |
| [Kyiv and Pittsburgh controls](scope-plan.md) | 2 | 0 / 0 | 0 | 0 | 0 |
| [Detroit station closure](street-review.md) | 1 | 0 / 0 | 0 | 0 | 0 |
| [Buffalo contingency guide](street-review.md) | 2 | 0 / 0 | 0 | 0 | 0 |
| [New municipal operator in Salvador](cabin-trial.md) | 2 | 0 / 2 | 0 | 0 | 2 |
| [New c2c and HTM operators](frozen-operators.md) | 2 | 0 / 0 | 0 | 0 | 0 |
| Other cases in that batch, including a campus instruction | 10 | 0 / 2 | 0 | 2 | 0 |
| [Earlier mixed development retest](relations-field.md) | 16 | 11 / 12 | 0 | 1 | 0 |
| [Familiar Boston archive](lamp-wording.md) | 151 | 124 / 124 | 0 | 0 | 0 |

Each count identifies a distinct (passage, ID) pair. Keep the samples separate. No numbered alternative appeared in the six eligible passages from four new operators. See [the separate closure audit](identity-audit.md) for what happens when a draft reuses an affected lift. Buffalo supplied two location instructions in one contingency guide. Both frozen readers located both exact destinations. Salvador contributed a single positive municipal event. The [unfamiliar-operator precision check](numbered-validation.md) still lacks an eligible positive. The labels are project judgments. The public survey measures editorial decisions on different examples.

## Why a numbered search result can fail the test

These examples from the 30 December follow-up search were screened before prediction. These were excluded from the earlier 184-passage comparison.

| Source | What the number actually means | Reason for exclusion |
|---|---|---|
| [Weihai station directions, China](https://qsyxxgk.weihai.gov.cn/art/2026/5/8/art_85547_2871858.html) | 2, 6 and 9 are parking entrances. Passengers then take a lift or escalator to another floor. | Ordinary directions with no equipment substitution. |
| [Incheon Transit station guide, South Korea](https://www.ictr.or.kr/main/subway/subwayStation.do?line_no=2&station_no=227) | The station inventory lists lifts 1 and 2 between the concourse and platform. | The table establishes that both exist. It gives no outage-specific instruction to switch lifts. |
| [Kikuna station, Japan](https://www.tokyu.co.jp/company/information/detail/53191.html) | Tokyu identifies 1, 2 and 3 as the lifts undergoing work in stages. | The operator was already represented. A list of affected lifts alone cannot label alternatives for each phase. |
| [Marymoor Village garage, United States](https://stlive.net/alert/22748) | A search result for alert 22748 directed riders from lift 1 to 2. At retrieval, the same address showed lift 1 restored. | This is a third-party copy for a familiar operator. The two versions cannot be combined into one passenger notice. |

The next eligible case needs an original operator notice from a new network, a stable copy of the specific outage version and an explicit instruction naming another passenger lift. Preserve that version privately, lock the labels and check the operator and template history before predicting. Keep qualifying negative controls too. The [prospective rule](operator-holdout.md) requires both predictions and true alternatives to assess precision and recall.

## What to test next

- **Can the reader find the equipment?** Both Salvador IDs were absent from both probes. Test equipment named by context, including numbered cabins linked to a named public elevator. Contrast these with numbered train cars, rail platforms and counts of operating units. An isolated word for cabin is ambiguous.
- **Can the reader determine who should use it?** Both IDs from the campus procedure and the single ID in the indexed club repair were present in the probes. The final suggestions left them out. Test conditional and fallback directions separately from equipment identification.
- **Would a change discard working behavior?** Three correct Boston links and both correct Genoa links were absent from both probes. The rest of the system can still find them. A filter that requires either probe before prediction would discard those correct links.

This is a diagnostic of the frozen release. No training, changes to thresholds, translation or input repairs were applied. Retain all exposed passages for regression testing. Compare a future revision on new operators and templates under the [existing decision rule](operator-holdout.md).

Run `python -B tools/reader_coverage.py` to recount the saved IDs. Add `--captures artifacts` with the full private sources to reproduce both versions and the two probes. This check reads only the registered source packets. It never loads human answers.
