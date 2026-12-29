# Both numbers match. What did the draft leave out?

**The source requires a station attendant. The draft keeps the same lift numbers but drops that requirement.** An editor checking only the numbers would see a match. Detour Loop now shows the condition beside the draft and keeps the decision with the editor.

Try **Test notices → Inspect one notice with the local AI → Same lift, missing condition** in the [offline replay](../README.md#try-the-decision-in-one-minute). Switch between the omitted, changed and preserved conditions, then try copying the closed lift. The example is invented. The local Python desk also accepts new passages.

![The source and draft both identify lifts 08 and 27. The editor sees that the source requires an attendant.](qualifiers-mobile.png)

## What happened on fresh sources?

**The 95% target remains unverified.** The [frozen follow-up](qualification-plan.md) has 12 passages from 11 publishers, including a secondary report about a familiar operator. No direct passenger lift outage from a new transit operator named a numbered replacement. Precision and recall for that target are undefined. We kept [every prediction and error](../data/assistance-qualification-results.json) and did not tune the reader against this batch.

| Task across the mixed sources | Earlier reader | Revised reader |
|---|---:|---:|
| Proposed affected IDs receiving a specific warning | 2/7 | 3/7 |
| Extra closures | 0 | 0 |
| Conditional directions held with evidence | 0/3 | 1/3 |
| Correct recommendations / all recommendations made | 1/2 | 1/2 |
| Correct recommendations / all labelled recommendations | 1/3 | 1/3 |
| Explicit alternative described only as available | 0/1 | 0/1 |

The recommendation result across this mixed set is **50% precision and 33% recall**. The three expected links come from just two facilities. This is a deliberately difficult sample, with no independent human adjudication. It cannot characterize all operators. For closure warnings all three alarms were justified, but four real restrictions were missed.

* **One new correct hold.** [HonorHealth](https://www.honorhealth.com/locations/specialty-care/orthopedics/pima-center) offers elevator 2 if elevator 1 is unavailable during construction. The revised reader holds the instruction with the condition and avoids asserting a definite outage.
* **One new warning.** The [Trenton Parking Authority minutes](https://tpanj.com/2022Docs/2021Minutes/pdf/August%2026%2C%202021%20Minutes.pdf#page=2) describe one lift as offline. Work on another lift is still being discussed. Only the first gets a warning.
* **Two missed conditions.** [Transport Victoria](https://transport.vic.gov.au/disruptions/disruptions-information/article/southern-cross-station-temporary-pedestrian-access-changes-from-september-2026-until-late-2027) redirects people needing lift access to another pair of platforms. [Asakura Kensei Hospital](https://www.a-kensei.jp/kenshin/map/en) assigns two circled ID numbers to different audiences. No platform was mistaken for a lift, but the access condition and both audience-specific alternatives were missed.
* **Four missed warnings.** A row in the [San Marcos status table](https://workrequest.csusm.edu/elevator/status.php) and three units in the [Waterloo maintenance bulletin](https://uwaterloo.ca/daily-bulletin/2020-08-25) were missed, including two hyphenated identifiers.
* **An overstatement.** Both readers treated the second elevator in an [archived Toronto storage notice](https://publicstoragecanada.com/self-storage-toronto/914-dupont-street/) as a recommendation. Our labels distinguish a statement of availability from an instruction. The historical notice may no longer be on the page.

[Irish Rail](https://www.irishrail.ie/en-ie/train-timetables/live-departure-train-times?HWAI%3DJS%21ajax=yes&HWAI%3DJS%21js=yes&key=Athy) and [Northern](https://www.northernrailway.co.uk/journey-planner/metrocentre-to-london-cannon-street) used platform numbers in outage text. Neither reader invented a lift ID. [PATCO](https://www.ridepatco.org/about/ada.html) describes a request for alternative transport. The [South Quay repost](https://www.trafficdelays.co.uk/south-quay-lift-disruption-tfl-station-access-updates/) is a separate check on a familiar operator. The [source log](qualification-plan.md) distinguishes indexed text, direct checks and shared sources.

## Would the editor be warned about an omission?

We removed a qualifying phrase in four **scripted drafts**, each paired with an unchanged copy. This [secondary experiment](omission-plan.md) uses the same sources. It adds no new evidence about generalization. A generic referral earns no credit for detecting a specific omission.

| Source group | Earlier reader | Revised reader | Incorrect omission warnings on unchanged copies |
|---|---:|---:|---:|
| Earlier Calgary policy | 0/1 | 1/1 | 0/1 |
| Fresh passages | 0/3 | 1/3 | 0/3 |

In the HonorHealth comparison both versions identified 2 in both passages. The earlier comparison reported matching IDs. The new comparison explicitly flags the dropped condition. The two remaining drafts were routed to manual review without explaining the omission. [Recorded outcomes](../data/assistance-omissions.json)

## Protection against regressions

* **Same data used to make the change.** On the [earlier follow-up](windows.md) confirmed closure warnings rose from 0/5 to 5/5, counting each language version separately. The conditional policy now gets a hold on a matching ID list. The garage alternative is identified as available for specific floors. [Retest readings](../data/assistance-qualifiers-retest.json)
* **848 earlier texts across 104 files.** No prior recommended ID or affected-lift ID disappeared. Seven readings changed. Four gained condition evidence and three gained warnings, one of those with an availability statement. This includes the retest above. It is an output comparison, not another accuracy sample.
* **132 familiar Boston notices selected for positive instructions.** All 188 recommendations and 132 affected-lift warnings were preserved. No additional ID errors. The earlier direction comparison still detects 73 scripted changes with zero flags on 62 controls. One ambiguous edit stays outside those counts.
* **Invented patterns.** On [30 templates with eight ID rotations](qualifiers-plan.md), correct recommendations rose from 72/112 to 112/112 and correct warnings from 16/128 to 128/128. Spurious restrictions fell from eight to zero. Holds with condition evidence rose from 0/64 to 64/64. Availability descriptions rose from 0/16 to 16/16. These are engineering checks on known patterns. [Original measurements](qualifiers-baseline.md)

The change adds rules for explicit conditional phrases, paired subjects, offline wording and some floor-limited availability statements. It preserves source offsets. Model weights and thresholds stayed fixed. Matching an ID list cannot approve a draft. An editor must confirm dates, restrictions, context and the latest operator guidance.

## Later comparison

The [access study](access.md) revisited these familiar passages, kept this first score and collected a separate batch after the reader was frozen.

## Reproduce the checks

```text
python -B tools/qualifier_check.py
python -B tools/qualifier_check.py --fresh
python -B tools/omission_check.py
python -B tools/instruction_audit.py --current
```

The repository recomputes the invented tests, Boston checks and counts from saved readings. Add `--captures artifacts` to the first three commands on the research machine to verify the private source fingerprints and replay predictions. Add `--history artifacts` to the first command for the 848-text comparison. No participant responses are used in these experiments.
