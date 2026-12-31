# Which direction needs a second look?

**Back Bay, Boston · October 2026** · [Try the main demo](https://saimanas2106.github.io/detour-loop/demo/) · [Inspect the replay](../tools/editor_value.py)

An editor has a draft that says **“Use elevator 853.”** A new alert mentions a shuttle. The old notice has no end time and its wording hasn't changed. What should the editor do?

| Published in UTC | What was known at that moment |
|---|---|
| 2026-10-11 21:40:34 | Alert **1038229** reports elevator **854** unavailable. Its boarding and exit instructions use **853**. It also mentions South Station. |
| 2026-10-15 23:32:01 | Alert **1039213** reports **853** unavailable and describes how to request a shuttle. It never directs anyone back to **854**. |

<details>
<summary><b>Would you reuse the 853 line, rewrite the entire notice or ask for confirmation?</b></summary>

**Pause the 853 instruction and ask for confirmation.** The first notice depends on the lift named in the second. Check the boarding and exit wording separately. Preserve the South Station option for independent verification. A shuttle mentioned for a different leg may not solve the original problem.

At **2026-10-16 01:14:01** the second notice was withdrawn. The original still had the same wording. Detour Loop drops the possible link and keeps the draft line under review. The withdrawal doesn't establish that the lift works.

| What the local engine shows for these two alerts | Old notice only | Both notices | Second withdrawn |
|---|---|---|---|
| Possible links | 0 | 1 | 0 |
| Specific match for the fictional 853 draft | None | Review | Review |
| Equipment status established? | No | No | No |

These are paraphrased public notices and a fictional draft. The historical replay checks only these two sources for the example. Neither an empty result nor an uncertain time window clears a passenger instruction.

</details>

## Does this matter beyond one example?

Of **571** Boston elevator alerts created from October 1 through December 27, 2026 UTC, none supplied an end time. A reminder based on expiry alone had no trigger. We looked for a different reason to check earlier wording. When a new alert first appeared, did an older, unchanged notice still point to that lift?

- **34 links** connected **26 earlier notices** to **32 new notices**. Of these links, **21 pointed back** in the new wording and **13 went one way**. A check requiring a loop would skip the latter.
- The links appeared on **25 of 88 UTC days**, with a **peak of 3 links** in a day. That gives the desk a sense of the extra reading this specific policy would generate. Carry-in alerts and later edits could change that workload.
- There were **21 distinct directions** between lift IDs. Alert 1038229 alone accounted for **7 links**. The first one-way case in publication order is the example above. These counts describe prompts. The number of incidents and the actual equipment states are unknown.
- **A lift-number index found exactly the same pairs.** Its input was each earlier description, or the heading if the description was empty. It matched standalone numbers other than the alert's own lift to the newly reported lift. Both methods used the same publication times and withdrawals. Agreement does not establish accuracy.

**What would a team gain?** If the desk already links numbers, the useful test is what happens next. Can an editor find the affected sentence, see both sources, keep other options visible and avoid carrying forward a decision after a change? [Try a draft that names an entrance instead of a number](https://saimanas2106.github.io/detour-loop/demo/#shortlist) or [inspect the review history test](review-marks.md).

## What is the extra work?

One comparison asks for a full read on every version except a withdrawal with unchanged text. The queue asks on first publication or a change to the heading or body, including a withdrawal with different wording. An independent exact text comparison produced the same set of read requests. The rest still require tracking.

| Created in | Alerts | Versions | Skip unchanged withdrawals | Read on text change | Difference | Clock checks |
|---|---:|---:|---:|---:|---:|---:|
| 2021 | 1,745 | 3,538 | 1,796 | 1,792 | 4 | 111 |
| 2022 | 1,804 | 5,333 | 3,539 | 1,841 | 1,698 | 133 |
| 2023 | 2,077 | 6,679 | 4,609 | 2,162 | 2,447 | 123 |
| 2024 | 2,059 | 5,687 | 3,636 | 2,139 | 1,497 | 139 |
| 2025 | 2,175 | 5,303 | 3,152 | 2,238 | 914 | 220 |
| 2026 | 2,488 | 5,197 | 2,812 | 2,587 | 225 | 159 |
| All six periods | 12,348 | 31,737 | 19,544 | 12,759 | 6,785 | 885 |
| Oct 1–Dec 27, 2026 only | 571 | 1,158 | 600 | 596 | 4 | 0 |

The last row is a subset of 2026. Across all six periods the queue classified the remaining versions as **12,249 timing** tasks and **6,729 log** entries. [Clock checks](review-clock.md) are additional. Each year starts with alerts created in that year. The last period ends before December 28 UTC. The six-year comparison excludes 26 ambiguous alert histories under the [existing selection rules](review-clock.md).

**A useful challenge for a buyer.** In the last row the difference was only four full reads. If every possible link required rereading the older notice once, that policy would mean **630 reading prompts** (596 + 34) instead of 600 in a queue that skips unchanged withdrawals and never checks earlier directions. That adds work and covers a different question. A desk with the same text comparison and number index could match both counts. Time per decision, unnecessary interruptions and missed directions need measurement with real editors.

<details>
<summary><b>Inspect every linked pair and reproduce the result</b></summary>

| Publication in UTC | Older ID | New ID | Lifts | Points back? |
|---|---:|---:|---|---|
| 2026-10-12 01:28:01 | 1038168 | 1038259 | 876 → 922 | Yes |
| 2026-10-13 20:58:01 | 1036639 | 1038591 | 885 → 884 | Yes |
| 2026-10-15 23:32:01 | 1038229 | 1039213 | 854 → 853 | No |
| 2026-10-17 04:07:02 | 1038229 | 1039434 | 854 → 853 | No |
| 2026-10-20 00:42:01 | 1038229 | 1039910 | 854 → 853 | No |
| 2026-10-22 08:54:02 | 1040420 | 1040421 | 903 → 907 | Yes |
| 2026-10-22 10:47:01 | 1040430 | 1040433 | 908 → 904 | Yes |
| 2026-10-24 11:37:01 | 1040767 | 1040922 | 841 → 842 | No |
| 2026-10-24 12:43:01 | 1040927 | 1040932 | 925 → 914 | Yes |
| 2026-10-29 14:04:01 | 1041954 | 1041965 | 918 → 901 | Yes |
| 2026-10-30 10:20:02 | 1042181 | 1042182 | 998 → 999 | Yes |
| 2026-10-30 10:24:26 | 1042182 | 1042183 | 999 → 998 | Yes |
| 2026-11-02 13:25:29 | 1042489 | 1042792 | 876 → 922 | No |
| 2026-11-05 04:56:02 | 1040767 | 1043540 | 841 → 842 | No |
| 2026-11-11 11:28:01 | 1044436 | 1044920 | 841 → 842 | No |
| 2026-11-26 10:08:01 | 1038229 | 1047673 | 854 → 853 | No |
| 2026-11-26 10:12:41 | 1038229 | 1047674 | 854 → 853 | No |
| 2026-12-01 10:06:02 | 1048278 | 1048281 | 719 → 717 | Yes |
| 2026-12-01 10:06:02 | 1048279 | 1048281 | 718 → 717 | Yes |
| 2026-12-06 07:28:01 | 1049172 | 1049317 | 831 → 830 | Yes |
| 2026-12-07 22:17:01 | 1049462 | 1049610 | 876 → 922 | Yes |
| 2026-12-08 18:58:02 | 1038229 | 1049765 | 854 → 853 | No |
| 2026-12-12 07:20:02 | 1038229 | 1050528 | 854 → 853 | No |
| 2026-12-13 21:54:03 | 1050689 | 1050743 | 718 → 717 | Yes |
| 2026-12-19 10:15:02 | 1051875 | 1051876 | 840 → 881 | Yes |
| 2026-12-20 14:59:01 | 1052016 | 1052017 | 876 → 922 | Yes |
| 2026-12-21 13:21:02 | 1052081 | 1052129 | 911 → 905 | No |
| 2026-12-22 15:37:02 | 1052295 | 1052308 | 841 → 842 | No |
| 2026-12-24 07:59:01 | 1052129 | 1052584 | 905 → 903 | Yes |
| 2026-12-24 08:06:01 | 1052129 | 1052585 | 905 → 904 | Yes |
| 2026-12-24 08:06:01 | 1052584 | 1052585 | 903 → 904 | Yes |
| 2026-12-25 03:01:01 | 1052718 | 1052719 | 899 → 900 | Yes |
| 2026-12-25 03:04:01 | 1052719 | 1052721 | 900 → 897 | Yes |
| 2026-12-25 10:53:02 | 1052733 | 1052734 | 901 → 918 | Yes |

All publications at a timestamp arrive together. Skip a pair if the older notice changed or was withdrawn at that instant. Only the first publication of the second alert qualifies. Each included version applies immediately and has no end time. Later withdrawals never bound earlier decisions. Repeated mentions within a pair count once. Carry-in alerts created before October are outside the comparison.

As a cross-check, a second calculation treats each earlier version as an interval ending at its next publication. It looks for new notices strictly inside those intervals. Both methods agree on every included pair and return direction. This checks chronology using the same extracted IDs. It supplies no independent judgement of the wording.

From the repository root with Python 3.11 or later, run the following offline. The last command waits for one fictional line. Try `Use elevator 853.` and then repeat with `Use elevator 854.`

```sh
python -B tools/editor_value.py
python -B tools/editor_value.py --list
python -B tools/editor_value.py --try-line
```

The offline check combines [publication records](../data/clock/2026.json) with [derived readings](../data/editor/late-2026.json). Each row in `refs` contains the alert ID, publication second, extracted targets and literal numbers. The offline path replays recorded extractions through the conflict engine. It also reads your example with the local draft checker. No text is uploaded.

For a separate check with DuckDB installed, run `python -B tools/editor_value.py --archive PATH_TO_PARQUET`. The file must match the [pinned source digest](../data/incidence.json). This checks the recent cohort against creation timestamps, reruns the frozen reader on the original text, rebuilds the number index and checks the links, disappearance times and example decisions. A later LAMP export can differ.

</details>

Data provided by **MassDOT** through [MBTA LAMP](https://performancedata.mbta.com/). This is a retrospective local analysis at a familiar operator. No independent label study, live routing, agency endorsement or staff savings are implied.
