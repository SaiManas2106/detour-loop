# How long did a review stay current?

[Try the first-decision replay](https://saimanas2106.github.io/detour-loop/window/) · [Plan committed before this comparison](https://github.com/SaiManas2106/detour-loop/commit/2333c88) · [Results and timestamps](../data/current-review.json) · [Calculation](../tools/current_review.py)

At Quincy Adams in Boston, a conflict lasted 11 minutes 26 seconds. An editor starting when the second outage took effect could finish a five-minute check with **6 minutes 26 seconds left**. Five-minute polling left **3 minutes 26 seconds**. The next hourly check came too late. [Inspect the two original alerts](recheck.md).

The question for a transit desk is whether earlier checks leave more time to use a decision while the evidence still matches. We followed every recorded revision across 19 historical alert pairs. **Immediate checks gave more time on 13 pairs and tied on six** compared with clock-aligned five-minute polling. They required three more attempts, costing 15 additional simulated minutes. Both schedules finished the last version of 15 pairs.

![Simulation with five minutes per attempt. Event checks kept decisions current for 71.7% of the average pair’s lifetime, versus 66.9% with five-minute checks. The respective costs were 105 and 90 editor minutes.](current-review.svg)

## A comparison at the same amount of work

With a **30-second notification delay**, the event schedule and five-minute polling each used **90 simulated minutes**. The average share of time with a current review was **70.7% versus 66.9%**. The event schedule gave more time on 13 cases and less on three, with three ties. A short delay happened to avoid some attempts invalidated by quick changes. This result is specific to these records. It provides a reason to test alert timing with real editors. It does not establish an optimal delay or staff savings.

| Check schedule | Mean share per pair | Current seconds out of 90,200 | Versions finished out of 28 | Pairs ever reviewed / final version reviewed | Attempts | Minutes invalidated / total |
|---|---:|---:|---:|---:|---:|---:|
| Alerts and scheduled starts, first decision only | 71.69% | 82,746 | 16 | 16 / 15 | 20 | 20 / 100 |
| Alerts and starts, including later revisions | 71.69% | 82,746 | 16 | 16 / 15 | 21 | 25 / 105 |
| Same, with a 30-second delay | 70.67% | 82,266 | 16 | 16 / 15 | 18 | 10 / 90 |
| Same, with a two-minute delay | 68.91% | 81,776 | 15 | 15 / 15 | 17 | 10 / 85 |
| Every five minutes | 66.87% | 80,150 | 15 | 15 / 15 | 18 | 15 / 90 |
| On the hour | 43.50% | 57,404 | 12 | 12 / 12 | 13 | 5 / 65 |

**When another check cannot help.** Alerts 531043 and 531044 overlapped for 384 seconds. The editor finished at second 300. A revision at second 370 ended the decision's validity after just 70 seconds. The final version lasted 14 seconds. Trying again consumed five more minutes with no additional coverage. That extra attempt explains the difference from the [first-decision replay](review-window.md). The editor would not know at dispatch that only 14 seconds remained. A changed notice still warrants withdrawing the old decision.

## How sensitive is the result?

The primary measure gives each pair equal weight. For each version, count seconds from a valid confirmation to that version's end. Add these seconds within each pair, divide by the pair's duration and then average the fractions. The total-seconds column instead gives long events more weight and counts simultaneous pairs separately. Neither measure is a count of riders or staff hours saved.

| Evidence and assumed review time | Alerts and starts | Five-minute polling across offsets | Hourly across offsets |
|---|---:|---:|---:|
| 19 pairs, 1 minute | 84.98% | 75.33–81.14% | 43.54–61.09% |
| 19 pairs, 5 minutes | 71.69% | 66.87–69.91% | 39.81–54.98% |
| 19 pairs, 10 minutes | 62.45% | 59.31–62.26% | 34.47–48.04% |
| 14 two-way pairs, 1 minute | 95.11% | 81.84–90.61% | 45.67–72.49% |
| 14 two-way pairs, 5 minutes | 78.29% | 73.15–76.41% | 41.82–66.14% |
| 14 two-way pairs, 10 minutes | 68.14% | 65.49–68.47% | 37.00–59.42% |

- With five-minute reviews, removing each of 17 groups connected by a shared alert left an advantage of **3.64–5.09 percentage points** over clock-aligned five-minute checks. These are sensitivity checks. Several alerts can still concern one station.
- At ten minutes on the two-way subset, the best shifted five-minute schedule beat immediate checks by 0.33 points. With a two-minute event delay on the 19 pairs, some shifted polling schedules also won at the featured review time.
- The [MassDOT data via MBTA LAMP](https://performancedata.mbta.com/) come from the same 988 eligible alerts with explicit ends among 13,920 closure alerts. We used the first continuous overlap for each of the 19 selected pairs. One simulated editor handles the available queue in arrival order with no other workload. Every policy reads the latest evidence at opening and confirmation. A changed version invalidates the attempt even at the exact end time. The editor can immediately retry if the conflict remains. [Full assumptions](current-review-plan.md).

Run `python -B tools/current_review.py` to verify every result and the chart offline. Run `python -B -m unittest tests.test_current_review` for the first-completion comparison and 300 separate small simulations using a second-by-second clock. The [volunteer study](timed-review.md) times individual draft questions, a different task.
