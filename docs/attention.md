# When should an editor reopen a notice?

**244 changes came from the clock alone.** Across two years of Boston elevator notices, 188 estimates ended and 56 scheduled windows began without a new publication. An editor who only watches the incoming messages would have no trigger at those instants. An expired estimate is a reason to check again. It cannot confirm that a lift reopened.

**Try it in Impact → When does the editor need to reread the text?** Change the comparison to include unchanged withdrawals. Then open the change counts for each year. Under **Review desk**, advance Maverick to 08:00 and expand the reason for the check. That incident is a separate 2026 illustration.

![Two Boston years show four and 1,698 fewer prompts under a baseline that skips unchanged withdrawals.](attention.png)

## Test the claim against a better baseline

Data provided by **MassDOT** via [MBTA LAMP](https://performancedata.mbta.com/). [Pinned archive and license](incidence.md) · [Test plan](attention-plan.md) · [Source checks](../tools/attention.py) · [Counts and first examples](../data/attention-results.json)

| Observation or simulated task | 2021 | 2022 |
|---|---:|---:|
| Alert IDs included | 1,745 | 1,804 |
| IDs with ambiguous revisions or identities, excluded | 7 | 4 |
| Publication versions | 3,538 | 5,333 |
| Unchanged withdrawals | 1,742 | 1,794 |
| Full reads if only unchanged withdrawals are skipped | 1,796 | 3,539 |
| First reads plus exact wording changes | 1,792 | 1,841 |
| **Difference under that comparison** | **4** | **1,698** |
| Scheduled starts or expiries without a publication | 111 | 133 |

Simply counting every publication as another full read would suggest 1,746 and 3,492 fewer prompts. That overstates the difference for an editor who already skips identical withdrawals. In 2021 one withdrawal changed the wording, so the comparison keeps it. Counting first appearances plus changes to the exact title or description gives 1,745 + 47 in 2021 and 1,804 + 37 in 2022. A basic text comparison at publication would find those same edits. Detour Loop also watches the time windows. An equivalent comparison with the same clock rules should tie this test.

Under the comparison shown by default, full-text prompts fell by **0.2% in 2021** and **48.0% in 2022**. The second year had 1,686 publication-only updates among the retained fields, compared with one in the first. Neither year predicts the next operator's workload. No person was timed. There is no measured saving in labor, money or passenger harm.

## Account for every event

A change is one alert at one instant, with every reason retained. The [queue](../revisions.py) asks the editor to read the new text when a notice appears or changes wording. If the same update changes timing as well, both reasons remain. A timing-only item asks for a time check. A timestamp-only update stays on the record. All sources remain visible. Missing or ambiguous inputs demand manual review.

| Mutually exclusive items | 2021 | 2022 |
|---|---:|---:|
| Read the wording | 1,792 | 1,841 |
| Check timing | 1,856 | 1,939 |
| Check publication record only | 1 | 1,686 |
| Total items | 3,649 | 5,466 |

There were **9,115 items** across **28,074 boundary checks**. The software agreed with a separate SQL query on the task and reasons at every check, including a replay with future versions and closure times withheld. This verifies consistency with the defined rules. The two years came from a familiar agency and were within the earlier forecast training period. The 2021 review task was new. The 2022 timing sample was already known. Calendar-year boundaries exclude older notices and later changes. For the archive comparison each heading and body is represented by an equality code valid only within one alert. No meaning is inferred from that code.

## Check the result

Run `python -B tools/attention.py` with standard Python. The reduced [2021](../data/attention-2021.json) and [2022](../data/revision-census.json) inputs are included. With the original local Parquet file and DuckDB, add `--archive PATH` to validate the input selection too.
