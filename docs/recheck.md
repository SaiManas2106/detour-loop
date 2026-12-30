# A detour loop that an hourly check would miss

[Could an editor finish before the evidence changes?](review-window.md) · [Try the one-editor simulation](https://saimanas2106.github.io/detour-loop/window/)

**Try it in the desk.** On the Maverick screen choose **Why timing matters** or open **Impact → See an 11-minute loop**. Compare hourly checks with checks every five minutes. Set the response delay to five minutes too. The regular schedule now catches one more pair. Check **Only pairs pointing both ways** to see how the comparison changes.

![A Quincy Adams timeline with regular and event-based checks on the same notice pairs.](schedule.png)

## Thirteen seconds made the difference

At Quincy Adams on May 5, 2025, notice 641743 reported lift 805 unavailable and recommended 736. Notice 641744 reported the reverse. All times below are Boston local time.

| Observation | Evidence available then | Editorial action |
|---|---|---|
| 07:46:47 | The second notice was published. Its window was due to begin in 13 seconds. | Plan a check at 07:47. The overlap had yet to begin. |
| 07:47:00 | Both instructions now referred to lifts in overlapping outage windows. Neither notice was revised at this second. | Hold both directions for verification. |
| 07:58:26 | Both notices were withdrawn. | Check for fresh evidence. Withdrawal cannot confirm restoration. |

The overlap lasted **11 minutes and 26 seconds**. Checks on the hour missed it. A desk that previews future overlaps could also warn earlier. Detour Loop shows the next known start or end on the current station screen. An earlier update takes priority. The preview does not run background checks or send reminders. The schedule comparison is a simulation.

## Which schedules would surface a warning?

[Plan committed before scoring](https://github.com/SaiManas2106/detour-loop/commit/db77347) · [Study design](recheck-plan.md) · [Recorded windows](../data/review-schedules.json) · [Replay](../tools/recheck.py)

| Check policy | At least one direction, 19 pairs | Both directions still present, 14 pairs | Median wait for pairs caught in the first column |
|---|---:|---:|---:|
| On the hour | 14 | 11 | 30 min |
| Every 30 minutes | 14 | 11 | 17 min 28.5 s |
| Every 15 minutes | 15 | 12 | 4 min 29 s |
| Every 5 minutes | 17 | 14 | 3 min 2 s |
| On either publication only | 18 | 13 | 0 s |
| On publication or a scheduled start, immediate | 19 | 14 | 0 s |
| Same triggers, 1 minute later | 17 | 14 | 1 min |
| Same triggers, 5 minutes later | 16 | 13 | 5 min |
| Same triggers, 15 minutes later | 14 | 11 | 15 min |

The scheduled start added **one pair** to the publication-only comparison. With zero delay, the desk surfaced three other scheduled overlaps 17 seconds sooner. Two windows lasted only 11 and 16 seconds. This explains why adding a minute of latency matters. Fixed checks align to the hour. Trying every whole-minute offset of the hourly schedule gives **12–16** of 19. Delays apply to each qualifying trigger within the window and use the verdict visible at the delayed instant. Earlier publications outside the window do not trigger a late check. End times are exclusive. A check must still find both directions in the stricter column.

**Selection matters.** Data provided by **MassDOT** via [MBTA LAMP](https://performancedata.mbta.com/). We screened 13,920 elevator closure alerts in the [pinned archive](incidence.md) from 2019 through December 27, 2026. Only 988 had an eligible interval with an explicit end, matching heading and sufficient timing information. The independent numeric screen found 19 alert pairs referencing one another in at least one direction, representing 17 different equipment pairs. It selected the first continuous overlap per pair. A second analysis stops when either direction is lost among pairs that initially pointed both ways. Some alerts share an incident. The illustration was selected after scoring.

The desk and simple numeric screen agreed on all 28 included segments. This comparison measures **when a warning would be visible** on those selected records. The screen does not establish that the wording was harmful or that the reader found every conflict. It omits unbounded overlaps and cannot estimate precision. The archive modification time approximates publication. Real feed delays, staff availability and action times are unknown. No agency endorsement or actual passenger impact is implied.

## A separate test with an unfamiliar railway

[DSB’s outage board](https://www.dsb.dk/trafikinformation/elevatorer/) listed 12 current elevator entries at nine stations in the December 29 capture. We tested the heading with each individual row. At København Syd, two entries named the affected lift. One used an abbreviation and a different track number. The other repeated the same number for the lift and track. The reader needs to distinguish those roles even when the digits match.

| Question | [First run](../data/assistance-dsb-first.json) | [Retest](../data/assistance-dsb-retest.json) |
|---|---:|---:|
| Explicitly affected IDs found | 0 of 2 | 2 of 2 |
| Extra affected IDs | 0 | 0 |
| Specific warnings on two simulated drafts reusing those lifts | 0 | 2 |
| Replacement IDs proposed on 12 rows | 0 | 0 |

Initially both drafts required a manual check. The [revision](../status_board.py) ties the equipment label to its row. An estimated return date requires an outage heading on the immediately preceding line. This narrow rule leaves the model’s recommendations intact. It does not interpret all Danish notices or combine rows from different stations. [Selection and source digests](../data/assistance-dsb.json) are public. The board changes over time. One AI-assisted reading supplied the labels.

No row recommended a numbered replacement. Precision and recall for that task are **undefined** here. On the existing [Sound Transit samples](cross-agency.md), all 55 expected recommendations in 62 notices were retained on local replay. Another 580 prior readings stayed unchanged. Those regression results may overlap and are separate from new-operator evidence.

## Reproduce the checks

Run these commands from the repository root with Python 3.11 or later.

~~~sh
python -B tools/recheck.py
python -B tools/board_check.py
python -B tools/board_check.py --current
python -B -m unittest tests.test_recheck tests.test_status_board
~~~

The public replay recomputes timing scores from the reduced records and checks the saved board results. To reproduce selection, decisions and the three Quincy Adams snapshots, add `--archive PATH` to the first command with DuckDB and the matching Parquet export. The board replay also accepts `--captures artifacts` on the collection computer to verify the original passages and rerun inference without redistributing the source text.
