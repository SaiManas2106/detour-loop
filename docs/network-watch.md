# A second look before reusing a lift instruction

**Try Impact → Compare Prague reports.** Turn **Compare both captures** off, then on. One additional station appears. Should the editor reuse an instruction that sends a reader to lift 398?

![Two saved reports differ on lift 398. Both report an outage for lift 012. Three other guides need an inventory check.](network-watch.png)

## What changes for the editor

[Prague Public Transit Company (DPP)](https://www.dpp.cz/cestovani/bezbarierove-cestovani/stav-vytahu-a-plosin) publishes a status list linked to station guides. Two saved views of that list disagree about lift 398 at [Budějovická](https://www.dpp.cz/cestovani/bezbarierove-cestovani/metro/trasa-c/Budejovicka). The direct copy lists it in service. The copy from a search index lists it out. **Hold the instruction and ask the operator which report applies.** Both copies list lift 012 at [Pankrác](https://www.dpp.cz/cestovani/bezbarierove-cestovani/metro/trasa-c/Pankrac) as out. Verify that reference before reuse too.

These are two views of **one changing source**. Only the direct copy has a known retrieval time, 28 December 2026 at 21:34 UTC. The event times and order are unknown. Differences may be ordinary cache lag. Neither outcome proves an operator error, an unsafe journey or restoration. The links open current pages, which may have changed.

| What the editor checks | Station pages | What triggers a check |
|---|---:|---|
| Whole collection | 45 | Read every linked guide |
| Station match using direct copy | 1 | One station reports an outage |
| Station match using both copies | 2 | Includes the disputed lift |
| Direct copy plus guide comparison | 4 | One status flag and three guides with unmatched numbers |
| Both copies plus guide comparison | 5 | Two status flags and the same three guides |

Station matching alone finds both affected guides. The reader points the editor to the printed numbers and identifies gaps that the status list alone cannot reveal. Of 85 distinct indexed station–lift pairs, 69 belong to 23 stations with multiple lifts. Passing on just the station name leaves more than one possibility in those cases. A failed match keeps the whole guide in review.

**Five numbers to check, across three guides.** At [Radlická](https://www.dpp.cz/cestovani/bezbarierove-cestovani/metro/trasa-b/radlicka), the heading uses 417 and the technical table uses 369. The status index contains 417. At [Bořislavka](https://www.dpp.cz/cestovani/bezbarierove-cestovani/metro/trasa-a/borislavka), lift 460 serves an underpass and the vestibule, with an explicit restriction on access to the platform. At [Prosek](https://www.dpp.cz/cestovani/bezbarierove-cestovani/metro/trasa-c/prosek), lifts 422, 423 and 424 link the vestibule to street level. The scope of the index may differ from that of the guide. Unmatched numbers remain visible. Silence about a lift gives no status information.

These are review candidates. The comparison measures neither staff minutes saved nor the number of people helped. An [editor trial](editor-trial.md) can test time to a correct decision, missed conflicts and unnecessary holds against an editor using station matching alone.

## What transferred to unseen stations?

We locked the [plan](network-watch-plan.md), then the [index and station split](https://github.com/SaiManas2106/detour-loop/commit/908b228) before inspecting the reserved guides. Three repeated transfer stations were grouped before partitioning. The 48 listings contain 100 equipment rows, including platform devices and repeated records. We kept 45 distinct guides, including six without an indexed lift. We excluded platform devices from lift scoring. Nine development guides include both observed outage examples. **The 36 reserved stations test identifier matching, not the handling of an unseen real outage.** The status list and the guides have the same publisher.

We [froze the reader](https://github.com/SaiManas2106/detour-loop/commit/43438ce) and [preserved its first readings](https://github.com/SaiManas2106/detour-loop/commit/e53b0fc) before looking at failures. Each station–lift pair counts once. An extra is a reference absent from the saved inventory, even when printed in the guide. Precision below measures agreement with that inventory.

| On the same 36 stations | Linked | Extra | Missed | Exact stations | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| Literal OsV label before each ID | 59 | 5 | 14 | 26 | 92.19% | 80.82% |
| Grouped labels, first reading | 64 | 5 | 9 | 29 | 92.75% | 87.67% |
| Expanded reader, known retest | 73 | 5 | 0 | 33 | 93.59% | 100% |

- **Repeated layouts.** Taking the first reserved guide per sequence of matched heading or table types and group sizes gives 12 guides, 30 links, one extra and no misses on the first reading. This grouping depends on the reader's output. All empty results share a group, so this score can hide failures. Among 18 reserved guides whose layout signature was absent from development, the first reader found 52 links, five extras and one miss. Neither subset replaces the whole test.
- **What changed on retest.** The reader now recognizes explicit registration labels and short codes tied to a lift noun, including in prose and table cells. Examples include [Národní třída](https://www.dpp.cz/cestovani/bezbarierove-cestovani/metro/trasa-b/Narodni-trida), [Palmovka](https://www.dpp.cz/cestovani/bezbarierove-cestovani/metro/trasa-b/Palmovka), [Opatov](https://www.dpp.cz/cestovani/bezbarierove-cestovani/metro/trasa-c/Opatov) and a restricted-use lift at [Nádraží Holešovice](https://www.dpp.cz/cestovani/bezbarierove-cestovani/metro/trasa-c/Nadrazi-Holesovice). No station names or particular lift numbers determine the matches. All five unmatched references remain.
- **Failure simulation.** In 85 runs, we marked one indexed station–lift pair out at a time in both copies and left all others listed. The literal, grouped and revised methods located a reference for 69, 76 and 85 runs respectively. All retained the correct station for review. These are simulations on familiar guides. Separately, two digit permutations on every guide changed numbers in the original fields, including unrelated dimensions. The revised reader preserved the section and changed each extracted ID as expected. This checks sensitivity to numbers within familiar wording.

## What this says about the 95% target

The [standalone outage reader](../location_reader.py) saw the two original Czech outage rows as **negative controls**. Neither recommends a replacement. It proposed no IDs for either. Both rows share one template, so precision and recall are undefined here. The station guide reader is a separate rule-based tool. These results leave the [earlier 22 correct, two extra and zero missed](context-results.md) unchanged. All positive links there come from Lyon. The next decisive test needs independently labeled, numbered replacement directions from other operators.

## Reproduce the comparison

Run `python -B tools/watch_audit.py` from the repository root. It recomputes the tables, checks both readings and simulates all 85 outages from the [status index](../data/station-index.json), [first output](../data/station-readings.json) and [retest](../data/station-retest.json). Run `python -B -m unittest tests.test_station_watch` to test the parser and fallback behavior. Run `python -B tools/replay.py` and open `artifacts/Detour-Loop.html` to use the desk offline.

The original pages and normalized indexed text stay local. With those captures, `python -B tools/watch_audit.py --captures` also verifies the index, re-reads both outage rows, re-extracts all guides and runs the digit changes. The public bundle reproduces scoring from derived fields. It cannot reconstruct historical pages from their hashes. No external editor or transit operator has validated the labels.
