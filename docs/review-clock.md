# What should the editor check when the feed goes quiet?

[Open the Boston demo](https://saimanas2106.github.io/detour-loop/demo/#boston) · [Plan fixed before scoring](https://github.com/SaiManas2106/detour-loop/commit/3887466) · [Queue](../review_clock.py) · [Independent check](../tools/clock_audit.py)

![The first revised notice arrived more than three hours after both estimates expired.](review-clock.svg)

At Maverick, both estimates ended at **07:02:24**. The first revised notice appeared at **10:13:55**. Waiting for either notice to change leaves **3 h 11 min 31 s** between the review deadline and the first new wording. At 08:00 the editor still has to verify both directions.

The times above are Boston local time on February 6, 2026. Alerts 695483 and 695484 are the same ones in the demo. The four demo times are observations. They differ from the times when the operator modified each alert. The earlier review time is calculated offline. There is no record of an editor receiving a notification.

## Why cancel reminders?

Consider alert **620448** for lift **957**. An update at 2025-01-01 19:48:07 UTC implied a check at 2025-01-01 21:48:16 UTC. The notice was withdrawn at 2025-01-01 21:35:43 UTC. That is 12 minutes and 33 seconds before the planned check. Review the withdrawal. Cancel the old reminder. A withdrawal cannot confirm a working lift.

Across 12,348 Boston alerts, each comparison keeps every one of the 31,737 publication events. The table counts only additional checks. Repeated reminders for the same alert and second count once.

| Policy | Checks when time changed the notice state | Obsolete prompts |
|---|---:|---:|
| React only to source updates | 0 | 0 |
| Keep every announced reminder | 885 | 358 |
| Recompute the next check on each update | 885 | 0 |

Of 1,258 distinct reminders, 15 coincided with updates. We merged those into the updates before counting additional prompts. The other 1,243 consisted of 885 checks triggered by time alone and 358 obsolete reminders. A scheduler with the same cancellation rules should tie this result.

The queue retained **227 starts and 658 end times** across 707 distinct alerts. After 581 of these 885 checks, the same alert had no other recorded change for over an hour. This measures a gap in information. It cannot establish an outage duration, human time savings or improved passenger outcomes.

## What changed across the years?

| Year | Eligible IDs | Excluded | Updates | Starts | Ends | Obsolete | Merged | Over 5 min | Over 15 min | Over 60 min |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2021 | 1,745 | 7 | 3,538 | 32 | 79 | 44 | 0 | 80 | 80 | 74 |
| 2022 | 1,804 | 4 | 5,333 | 24 | 109 | 37 | 0 | 92 | 92 | 89 |
| 2023 | 2,077 | 7 | 6,679 | 37 | 86 | 71 | 0 | 59 | 58 | 55 |
| 2024 | 2,059 | 0 | 5,687 | 45 | 94 | 76 | 0 | 86 | 85 | 74 |
| 2025 | 2,175 | 4 | 5,303 | 47 | 173 | 57 | 2 | 152 | 149 | 145 |
| 2026 | 2,488 | 4 | 5,197 | 42 | 117 | 73 | 13 | 147 | 146 | 144 |
| Total | 12,348 | 26 | 31,737 | 227 | 658 | 358 | 15 | 616 | 610 | 581 |

Each time column counts changes triggered by the clock with no subsequent event on the same alert through the stated horizon. Counts overlap. An update or time change exactly at the horizon ends the gap. If the year ends first the gap is unresolved and excluded from confirmed counts.

* 5 minutes · 616 still quiet, 269 changed, 0 unresolved.
* 15 minutes · 610 still quiet, 275 changed, 0 unresolved.
* 60 minutes · 581 still quiet, 304 changed, 0 unresolved.

## Verify the evidence

Run `python -B tools/clock_audit.py`. The current queue produced 32,622 tasks. A separate SQLite query reconstructed the same alert, lift, second, trigger, prior state, new state, reasons and task in every case. The replay includes the 244 clock changes from the earlier [two-year study](attention.md). Do not add them again.

Use `--alert 695483` to see the history of the first Maverick alert or `--alert 620448` to inspect the withdrawn example. These inspection times are UTC. With the original pinned Parquet and DuckDB, add `--archive PATH` to rebuild all six cohorts. The standard verification is offline and requires only Python 3.11 or later.

Data provided by MassDOT through [MBTA LAMP](https://performancedata.mbta.com/). [Archive digest and terms](incidence.md) · [Selection and SQL](../tools/revision_audit.py) · [2021](../data/attention-2021.json) · [2022](../data/revision-census.json) · [2023–26](../data/clock)

Each UTC year includes elevator alerts created within that year. The final cohort stops before December 28, 2026. Older ongoing notices and revisions beyond the cutoff are excluded. We omit ambiguous same-second versions and uncertain lift identities. The data rows contain publication, withdrawal, start, end, lift and two within-alert equality codes for heading and description. Publication uses the recorded modification time as a proxy. All withdrawals in the sample were visible by publication of the corresponding version.

This is a historical comparison at one familiar operator. The caller advances the clock. It does not poll a service or send messages. The private Sprite supplied the separate five-station demonstration. This six-period queue test ran locally. It does not evaluate unseen-agency extraction.

## Try a local stream

Run `python -B review_clock.py --stdin`. Enter one JSON object per line, with all simultaneous updates together. The example uses fictional UTC seconds and two lifts. No notice text is returned.

```jsonl
{"at":100,"notices":[{"id":"a","lift":"71","modified":100,"start":99,"end":150},{"id":"b","lift":"72","modified":100,"start":99,"end":150}]}
{"at":130,"notices":[{"id":"b","lift":"72","modified":130,"closed":130}]}
{"at":150}
```

At 130, review the withdrawal of b. At 150, only a requires a time check. To restart, replay the ordered inputs. Send complete versions for one operator, using whole seconds and one stable alert ID per source. Only include a withdrawal once observed. Missing or invalid time windows need manual verification. The program writes no files.
