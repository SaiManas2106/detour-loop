# First review of the 2023 notices

The frozen engine found **24 of 25 labeled references**, with no extra flags. A time-aware numeric search matched it. The missed recommendation appeared only in a heading. After seeing that miss, the team added a heading check. The new result, 25 of 25, is a regression measurement on the same examples.

The [confirmation plan](confirmation-plan.md) fixed the starting engine at `3840ad2`. A separate AI-assisted review [selected and labeled 32 pairs](confirmation.md) without consulting implementation predictions. All 64 alert IDs are distinct and disjoint from the 273 unique IDs in the previous 2024 and 2025 scoring sets, development cases, South Station example and recorded incidence witnesses. Stations and wording can recur across years. All 250 revision rows have modification times no later than their observation. The inputs omit later withdrawal dates.

## What counted

A reference means one notice recommends the other lift in the pair. Repeated mentions count once per direction. A reciprocal pair has two directions. An exact pair has precisely the same directions as the labels. Six references had two applicable bounded windows. Nineteen involved at least one open end and warranted only a review lead.

| Method on the frozen input | Labeled links found | Extra flags | Missed links | Exact pairs |
|---|---:|---:|---:|---:|
| Number in latest description | 24/25 | 15 | 1 | 22/32 |
| Same number check with time and withdrawal filters | 24/25 | 0 | 1 | 31/32 |
| First review, descriptions only | 24/25 | 0 | 1 | 31/32 |
| First archive watch with 24-hour triage | 19/25 | 0 | 6 | 29/32 |
| First bounded check, scored against bounded labels only | 6/6 | 0 | 0 | 32/32 |
| Later regression including the heading check | 25/25 | 0 | 0 | 32/32 |

The first review had 96% recall and 100% precision on these selected links. It found all six bounded references and 18 of 19 uncertain references. The 32 exact pairs for the bounded check include 28 pairs with no bounded label. Only four pairs test positive findings in that row. The [project targets](round-two-plan.md) of 90% candidate recall and no extra bounded flags were met by the review engine. The watch recovered 76% of labeled links. It deliberately omits stale evidence.

## Every discrepancy

**Heading-only direction.** In Y23-24 at Kendall/MIT, notice 516535 had an empty description for 756. Its heading recommended 757. Notice 526493 recommended 756 in the opposite direction. Both numeric baselines and the original review missed 756 → 757. The updated engine picked it up as an uncertain lead. There is no evidence here of a gain over a simple baseline that also reads headings.

**Older notices.** The 24-hour watch set aside both directions in each of three pairs. This accounts for all six of its misses, including the heading-only direction above.

| Case | Older lift and alert ID | Age at observation | Two directions skipped |
|---|---|---:|---|
| Y23-06 Aquarium | 924, alert 489152 | 51.4 hours | 915 ↔ 924 |
| Y23-17 Alewife | 814, alert 508805 | 25.9 hours | 814 ↔ 815 |
| Y23-24 Kendall/MIT | 756, alert 516535 | 39.0 days | 756 ↔ 757 |

The age runs from the later of the start and the last known revision. An editor should inspect the stale record separately. Neither its age nor its absence from the lead list establishes restored service. The heading change leaves this watch policy and its six misses unchanged.

**Numeric search without time checks.** All 15 extra flags came from nine pairs. The time-aware baseline removed all 15.

| Why the windows did not qualify | Cases and extra directions |
|---|---|
| Notice withdrawn | Y23-01 965 ↔ 966, Y23-07 898 → 900, Y23-15 920 ↔ 921, Y23-28 713 ↔ 714 |
| Estimate reached its exclusive end | Y23-05 903 ↔ 904, Y23-31 962 → 963 |
| Scheduled window had yet to begin | Y23-19 918 ↔ 927, Y23-21 823 → 808, Y23-25 953 ↔ 954 |

Both abbreviated requests at Lynn in Y23-13 were labeled positive. Excluding that ambiguous pair leaves 22 of 23 expected links found by the first review and zero extra flags. The chosen sample favors difficult numbered cases. It cannot measure rider outcomes, operational reliability, performance in another network or expected error rates on future data.

## Verify offline

Run `python -B tools/confirm.py` from the repository root. The [verifier](../tools/confirm.py) checks the [frozen inputs](../data/confirmation.json), alert ID separation, visible times, bounded labels and [first score](../data/confirmation-results.json). It reuses the 2025 comparison with heading processing disabled to reproduce the original decisions, then reports the current regression separately. The original score has LF-normalized SHA-256 `dabc951685760c402534b58181225ac110af7ac4f1744bb68194684ac0378909`.

Data provided by **MassDOT** through [MBTA LAMP](https://performancedata.mbta.com/). Independent historical study. No travel guidance, endorsement or service guarantee.
