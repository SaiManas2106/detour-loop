# Does an earlier warning leave time to act?

[**Try the interactive replay**](https://saimanas2106.github.io/detour-loop/window/) · [Plan committed before scoring](https://github.com/SaiManas2106/detour-loop/commit/33f56a6) · [Historical inputs](../data/review-schedules.json) · [All outcomes](../data/review-capacity.json)

A notice tells a rider to take the very lift that a second notice says is unavailable. Even when software spots the conflict, an editor needs time to check the original directions. If the evidence changes during the read, the editor needs to check again.

**In a replay with one editor and five minutes per attempt, checking new alerts and scheduled starts left time to finish 16 of 19 reviews.** That was four more than hourly checks and one more than checks every five minutes on the clock. The extra opportunities required more work. The schedules needed 20, 13 and 18 attempts respectively. A manager could use this comparison to decide whether to test earlier checks on short-lived cases.

[![A comparison of all five schedules, review effort and the Quincy Adams example](review-window.png)](https://saimanas2106.github.io/detour-loop/window/)

**After the first decision**, a revision can reopen the case. [See the full comparison](current-review.md) including the last version of every pair, delivery delays and a comparison at 90 minutes of simulated work.

## Try the decision

1. Leave the review time at five minutes. At Quincy Adams on 5 May 2025 the two outage windows began to overlap **13 seconds after** the second publication. A check at the scheduled start caught the pair at 07:47 Boston time. A five-minute read would have finished with **6 minutes 26 seconds** remaining. Select **Compare with hourly checks**. Both notices had been withdrawn by the next check.
2. Select **Every 5 minutes**. The first flag came three minutes after the overlap began. Now the same review finishes with 3 minutes 26 seconds left. Change the review time to ten minutes and switch back to **Alerts + starts**. Timing determines which of those two reviews can still finish.
3. Open the list of individual decisions. For alerts 522249 and 522250, the evidence changed after 17 seconds and again after 77. With a five-minute budget the first attempt expired. Two other pairs were waiting. The editor retried the first pair at minute 15 and finished it at minute 20. Both attempts count as work, with one completed review.

## Five-minute scenario

| When the desk checks | Flagged | Completed | Completed with two-way evidence in the separate sample | Attempts that became stale / all attempts | Completions across polling offsets |
|---|---:|---:|---:|---:|---:|
| Publications and scheduled starts | 19 | 16 | 13/14 | 4/20 | — |
| Publications alone | 18 | 15 | 12/14 | 4/19 | — |
| Every 5 minutes | 17 | 15 | 12/14 | 3/18 | 15–16 |
| Every 15 minutes | 15 | 14 | 11/14 | 2/16 | 14–16 |
| On the hour | 14 | 12 | 11/14 | 1/13 | 12–15 |

The main counts use clock-aligned checks. Shifting the first check by whole minutes shows that some five- and fifteen-minute schedules tie the event policy. Checking immediately gave more coverage than hourly polling at every tested offset for the 19 pairs. It also consumed **100 simulated minutes versus 65**. Of those, 20 and 5 minutes respectively were spent on invalidated attempts. No measured labor savings follow from this example.

**Missed even with immediate checks.** Alerts 484450 and 484451 first changed after 234 seconds and the overlap ended after 262. The five-minute read was too slow. The other two unsuccessful pairs lasted only 11 and 16 seconds. Under hourly polling the first two pairs (339808 with 339826, then 339826 with 339827) had only 20 seconds left when detected. One review became stale and one expired while waiting. Giving each pair its own editor did not improve the completed count for any of the five clock-aligned scenarios at this budget.

## What the simulation assumes

- [MassDOT via MBTA LAMP](https://performancedata.mbta.com/) supplied the historical records. The existing [time-window study](recheck.md) screened 13,920 closure alerts from 2019 through December 27, 2026. Only 988 met the timing requirements. We kept the first continuous overlap for each of the 19 selected pairs. Some share a notice or equipment. A separate 14-pair run requires references in both directions until completion. It has its own queue.
- One available editor takes the next flag in arrival order, breaking ties by the pair of alert IDs. There are no outside interruptions or delivery delays. A newer version replaces the one waiting in line. Reading uses the latest visible version. A finish at the boundary is too late. If a pair remains active after an invalidated attempt, the editor immediately puts it at the back of the queue. The simulation requires one successful review per pair. It omits subsequent work.
- The [zero-time comparison](../tools/recheck.py) reproduces the original counts. [Tests](../tests/test_review_capacity.py) also compare 225 synthetic schedules against a separate second-by-second clock. The public page includes **90 combinations** of review time, evidence requirements and schedule. It contains only historical identifiers, timing data and simulation results.
- The figures describe review opportunities on selected records. They cannot establish accuracy on new agencies, staffing needs, actual review speed, live elevator status or passenger outcomes. The [volunteer timing study](timed-review.md) measures individual draft questions, a different task. No agency endorsement.

## Reproduce

Run `python -B tools/review_capacity.py` from the repository root and open `artifacts/Review-window.html` offline. Add `--check` to verify the built page against the source. With Chromium and Playwright installed, run `node tools/check_review_capacity.cjs` locally or with `--published` to verify the public release. The [original archive procedure](recheck.md) also checks the historical inputs.
