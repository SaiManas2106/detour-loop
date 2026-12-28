# Evidence for the historical replay and editor review test

Data provided by **MassDOT**, via the [MBTA LAMP public catalog](https://performancedata.mbta.com/). This independent historical analysis carries no agency endorsement or guarantee. Never use these extracts to plan a trip. The original source data remain subject to the [MassDOT developer agreement](https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf). No ownership of the source data is claimed. Keep this acknowledgment with the extracts. A code license does not relicense agency data.

## Reproduce the extracts

The [public alerts export](https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet) changes over time. The export checked on 28 December 2026 was 136,803,594 bytes and was last modified at 11:22:33 UTC. Its SHA-256 was `d99cb97f8140e3c29f063da1451f61abe4ddb942192c67ee15c2d88e5318db24`. The two JSON extracts include the source wording needed for offline review. The full archive is unnecessary for the app and is not redistributed here.

For a new extraction, use Python 3.11+ in a separate environment. Save the Parquet file outside the repository. DuckDB is required only for archive work. Run these commands from the repository root.

```sh
python -m pip install duckdb==2.0.1
python tools/extract.py /path/to/LAMP_RT_ALERTS.parquet
```

By default [the extractor](../tools/extract.py) checks the source digest and both tracked files. A newer export can be compared with `--allow-updated`. To inspect the differences without changing the saved evidence, combine that flag with `--out rerun` for a new local directory. Review later data corrections separately.

## What the fields mean

Each row is a distinct projection of an `ELEVATOR_CLOSURE` record. LAMP repeats records across entities and time intervals. Preserve different facilities, revisions and periods. In [the dictionary](https://github.com/mbta/lamp/blob/main/Data_Dictionary.md#lamp_rt_alerts), times are UTC epoch seconds. The English text is preserved including capitalization, line endings and source typos.

| JSON field | Meaning |
|---|---|
| id, lift | Alert ID and informed entity facility ID as strings |
| station | Local key for a scenario. One scenario can involve more than one station. Read the source header to identify the actual site. |
| modified | Last modification timestamp, a proxy for when that version was knowable. This cannot tell when a passenger received it. |
| start, end | The legacy active period, interpreted as start inclusive and end exclusive for the replay |
| closed | Closure timestamp for the alert. Closing versions can omit both period bounds. Closing a notice does not establish restored service. |
| header, text | Original English heading and description |
| certainty | Source duration certainty |

[MBTA duration semantics](https://github.com/mbta/gtfs-documentation/blob/master/reference/gtfs-realtime.md#enum-durationcertainty) differentiate known, estimated and unknown ends. Open-ended notices can remain in force until further notice. Estimated ends expire as evidence for this replay without proving anything about equipment. [GTFS guidance](https://gtfs.org/resources/mobilitydata-recommendations/gtfs-realtime-service-alerts/guidelines/) explains why publication and impact periods can differ. This archive supplies the legacy active period. A timing overlap is evidence about two messages. It cannot establish physical outages, service hours, cause, whether an accessible path existed or passenger harm.

## Development examples

[advisories.json](../data/advisories.json) contains 40 rows across ten alert IDs, including closing records. The replay should first select the latest version per ID at or before the review time, then inspect active periods and closure. Doing these steps in reverse can expose superseded instructions. Each scenario is a selected pair, so an unmentioned alternative remains unverified.

| Pair and UTC example | Alert IDs | Question for the editor |
|---|---|---|
| Chinatown and Downtown Crossing, 15 Oct 2025 09:50 | 665121, 672214 | The exit via 891 differs from the boarding instructions via 922. Which clause warrants review? |
| Wonderland, 24 Jan 2026 10:45 | 690861, 690862 | Both messages also list 702. Does the review preserve the unverified option? |
| Maverick, 6 Feb 2026 10:05 and 15:15 | 695483, 695484 | Initially each message names the other lift. Can an editor see the Wood Island shuttle wording only after the later revisions? |
| Assembly, 28 Feb 2026 17:30 | 700846, 700847 | Both paths involve two lifts in sequence. Which instruction depends on the other unavailable lift? |
| Quincy Adams, 17 Mar 2026 12:40 | 702889, 702890 | Does a lobby-to-garage warning stay scoped to the garage connection? |

The [incidence study](incidence.md) describes the separate 2026 screen. None of its 2026 examples count toward the earlier holdout.

## What the 2024 test can and cannot tell us

[holdout.json](../data/holdout.json) contains 24 deliberately selected pairs, 48 unique alert IDs and 97 source rows. Each case includes prior revisions available by its chosen second. Later rows were excluded at extraction. The review instants fall in 2024. One case includes earlier history from 2023. The stations and facility numbers can recur across years. Separate alert IDs remove incident overlap without guaranteeing new phrasing.

A separate AI research pass selected and labeled the cases before inspecting the engine implementation or any predictions. This is a retrospective, hand-selected challenge set. No human panel or transit authority adjudicated it. The candidate screen searched for paired notices, some naming the other lift, others sharing a station or occurring close together. It used revision boundaries to locate useful instants. Review of the English clauses and time bounds then fixed each expected result. The sample intentionally favors directly numbered references and difficult controls. It cannot estimate a rate across the network. The script reproduces the selected examples using their fixed IDs, instants and labels.

The question is whether an editor should review a **specific numbered instruction** in the two provided notices. Count a directed edge from the lift in the originating alert to the one it tells people to use. It counts only if both notices apply at the review time or are still open-ended. A named option still deserves review when the same message gives an alternative. Repeated mentions of the same edge count once. Unrelated notices outside that pair were not examined for this test. An empty answer means no such edge in the selected pair. It says nothing about route availability.

### Label notes for all 24 cases

| Case | Expected references | Reason |
|---|---|---|
| 01 Haymarket | 907 → 906 | The Green Line transfer names 906. |
| 02 State | 803 → 892 | Forest Hills boarding relies on a lift at Downtown Crossing. |
| 03 Beachmont | None | Both latest versions now mention a shuttle. |
| 04 Wonderland | 708 → 703 | 703 is one of three alternatives. |
| 05 South Station | None | The other referenced lifts differ from the pair. |
| 06 Sullivan Square | 840 ↔ 881 | Each suggests the opposite platform's lift. |
| 07 Downtown Crossing | 998 ↔ 999 | Each recommends using the other nearby lift. |
| 08 Davis | None | Both describe shuttle access and a bus option. |
| 09 Savin Hill | None | Shuttle and entrance instructions have no cross-reference. |
| 10 Wonderland | 711 → 710 | The Ocean Boulevard instructions use 710. |
| 11 South Station | 949 ↔ 926 | The mutual instructions coexist with another option. |
| 12 Courthouse | 937 ↔ 938 | Both detours rely on the other platform's lift. |
| 13 North Station | 909 → 731 | The alternate exit references 731. |
| 14 Oak Grove | None | Shuttle revisions supersede earlier references. |
| 15 Alewife | 815 ↔ 814 | Each recommends the adjacent lift. |
| 16 Fields Corner | None | New shuttle language supersedes older routing. |
| 17 Downtown Crossing | None | References to other lifts at Park Street. |
| 18 Shawmut | None | Both revised messages have shuttle instructions. |
| 19 South Station | 918 → 919 | Silver Line boarding relies on 919. |
| 20 Kenmore | 948 → 972 | Busway instructions use 972. |
| 21 Wood Island | None | The transfers name train movements. |
| 22 North Station | None | The notice for 910 has closed. |
| 23 Revere Beach | None | The revised start for 884 is in the future. |
| 24 Medford/Tufts | 770 ↔ 772 | Each recommends the nearby lift. |

### Recorded run

Run `python tools/evaluate.py` from the repository root to verify [results.json](../data/results.json) with the standard library. The evaluation script checks the frozen input and compares the new report with the saved one. It calls the engine with only the source rows and review time. It records every extra and missing edge by method. The `--write` flag replaces the recorded report and is unnecessary for verification.

| Method | Matching references | Extra flags | Missed | Exact cases |
|---|---:|---:|---:|---:|
| Flag both directions at the same station in the current window | 18 | 24 | 1 | 8/24 |
| Search exact numbers in the latest descriptions, ignoring status | 19 | 4 | 0 | 22/24 |
| Search exact numbers with time and closure checks | 19 | 0 | 0 | 24/24 |
| Agent review candidates, including uncertain matches | 19 | 0 | 0 | 24/24 |
| Agent flags with explicit time bounds on both sides | 0 | 0 | 19 | 11/24 |

**The strongest simple baseline tied the agent.** All 19 expected references in the 13 positive cases involved an open-ended notice. They were presented as possible concerns. The agent produced zero confirmed conflicts, so precision for that stricter subset is undefined. Overall, 22 of 24 cases returned an unknown status and two returned limited. The reference score says nothing about whether an editor's entire job was completed. This exercise cannot validate confirmed conflict accuracy, unresolved route alternatives, the value of AI or the benefit of a hosted connector. Those are different questions.

