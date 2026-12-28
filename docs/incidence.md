# How often do elevator notices refer to one another?

**Five pairs qualified under a narrow, time-bounded screen.** Three required following an instruction that named the other unavailable lift. Two mentioned that lift alongside another option. This is a reason to check wording carefully. A blanket rule that rejects every option in a message would lose useful context.

Data provided by **MassDOT**, accessed via the [MBTA LAMP catalog](https://performancedata.mbta.com/). Independent historical study. No travel advice, guarantees or agency endorsement. See the [developer agreement](https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf) and [field definitions](https://github.com/mbta/lamp/blob/main/Data_Dictionary.md#lamp_rt_alerts).

## What we counted

The study includes alerts created from 1 January 2026 at 00:00 UTC through 27 December 2026 inclusive. Revisions on or after 28 December 00:00 UTC are excluded, including one later closure. This selects alerts created within the period. Older ongoing alerts fall outside the study.

The export repeats each message for different affected entities and active periods. In this cohort, **73,578 source rows** reduced to **5,220 alert revisions** of **2,492 distinct elevator closure alerts**. Only 177 alerts had an explicit end on any revision. The primary screen is deliberately narrow. It cannot estimate a systemwide conflict rate.

| Screen | Explicit end on both notices | Also include open ends bounded retrospectively |
|---|---:|---:|
| Alert IDs with at least one eligible interval | 159 | 2,388 |
| Of those, IDs naming another lift | 108 | 1,802 |
| Distinct overlapping alert pairs with at least one reference to the other lift | 5 | 160 |
| Of those, pairs with references in both directions | 5 | 82 |
| Reciprocal pairs with at least 10 minutes of overlap | 5 | 64 |
| Reciprocal pairs with at least 60 minutes of overlap | 5 | 44 |
| Different unordered facility pairs among all reciprocal pairs | 4 | 36 |

The right column includes the left column. The 82 are **screening candidates**. Multiple alerts can describe the same situation. References can be warnings, alternatives, transfers or instructions for different directions. We cannot infer 82 incidents, whether equipment actually failed or whether anyone received an instruction.

**Coverage changed during the year.** All five primary pairs fall in January through March. Among 571 alerts created from 1 October through 27 December, zero had explicit end times in the reviewed versions. A checker that requires both ends will abstain on these cases. Report possible overlaps separately for human review. The strict result cannot be extrapolated to current coverage. Repeat the scan with `--start 2026-10-01 --stop 2026-12-28` to see this subset.

## Manual review of the five primary pairs

The dates and intervals below are UTC. Each interval describes the two selected versions of the messages. Estimated end times are bounds on the screening window, with no claim about restoration times.

| Date and UTC overlap | Alert IDs | Facility IDs | What the descriptions say, paraphrased |
|---|---|---|---|
| 24 Jan 10:43:08-12:43:23 | 690861 and 690862 | 701 and 703 | At Wonderland both messages also mention 702 as another option. Retain it for separate review. |
| 6 Feb 10:02:18-12:02:24 | 695483 and 695484 | 965 and 966 | Both boarding and exit directions at Maverick rely on the opposing lift. Later versions mentioned a shuttle. |
| 24 Feb 12:19:01-14:20:24 | 699758 and 699759 | 701 and 703 | The Wonderland wording recurs with different IDs. This is a second pair in the same location. |
| 28 Feb 17:26:26-19:26:20 | 700846 and 700847 | 716 and 719 | At Assembly each direction calls for two lifts in sequence. Both sequences require one flagged by the other message. |
| 17 Mar 12:35:26-14:35:34 | 702889 and 702890 | 806 and 807 | At Quincy Adams each directs passengers to the other lift on the garage connection. |

The **Wonderland** case is the most useful counterexample. A two-node cycle detector finds the reciprocal references. It cannot determine on its own that the word “or” leaves a third option in the text, or whether that lift was available. A responsible review keeps that question open.

## Reproduce the scan

1. Download the [public Parquet export](https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet) outside the repository. The server replaces this file periodically.
2. Use a separate Python 3.11+ environment with DuckDB. The original run used Python 3.14.6 and DuckDB 2.0.1. The application does not need this dependency. Run from the repository root.

```sh
python -m pip install duckdb==2.0.1
python tools/scan_archive.py /path/to/LAMP_RT_ALERTS.parquet --output rerun.json
```

The script operates offline. [Recorded results](../data/incidence.json) include IDs, modification times, the selected overlap for each pair and the source digest. The 28 December export, last modified at 11:22:33 UTC, was 136,803,594 bytes. Its SHA-256 was `d99cb97f8140e3c29f063da1451f61abe4ddb942192c67ee15c2d88e5318db24`. A changed digest means a different source snapshot. Later corrections may change the result.

## Method and limitations

1. Select the IDs with an `ELEVATOR_CLOSURE` revision in the cohort. Preserve all prior-to-cutoff versions for those IDs, including later wording and closure rows. Group by ID, modification time and the fields used for this study. Skip ambiguous versions with multiple different combinations of facility, period, wording, effect or closure after deduplication. No such ties remained here.
2. Require the singular elevator number in the English heading to match the structured facility ID. This excluded 29 revisions, including unnamed and multi-lift headings. Require a start. The interval begins at the latest of publication proxy, active start and study start. Modified time is a proxy for what was available, not when passengers saw it.
3. Stop at the earliest of explicit active end, closure, next modification or study cutoff. Use half-open intervals. Skip empty intervals. In the sensitivity analysis only, a missing active end can be bounded by a later observed revision or closure before cutoff. No open record qualifies from age or the cutoff alone. This is a retrospective counting rule. The live review must withhold judgment on uncertain timing.
4. Extract numeric references following “Elevator” or “Elevators” in English descriptions, including lists. Ignore self-references. Count a reciprocal pair only if two distinct IDs simultaneously name each other's facility. Group once by unordered alert IDs and keep the longest matching overlap between two single revisions. Duration thresholds apply to that overlap, without adding separate periods.
5. The simple scan misses unnumbered references and cannot classify negations, directions or alternatives. It is intentionally independent of the agent. Its results describe a source-data pattern. They measure neither detection accuracy nor the benefit of semantic retrieval. The five reviewed pairs are examples for development and must stay outside the independent evaluation.
