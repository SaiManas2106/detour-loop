# When a notice sends riders back to a broken lift

**Follow-up** · [Reveal the missing heading](field-loss.md) to compare the same 110 revisions in four layouts. The body-only version retained the passenger recommendations and lost 96 specific closure warnings.

A historical Tufts Medical Center alert listed **858** as unavailable, then recommended **858** to passengers. Both readers extracted the instruction correctly. The frozen editor also warned about that specific lift when given a draft suggesting it. An editor has a reason to stop, inspect the two statements and ask the operator for clarification before reusing either one.

That is alert 533160, revised on 31 October 2023 at 19:23:46 UTC. It illustrates the difference between copying a number correctly and deciding whether a bulletin is safe to reuse. The record establishes a conflict in the wording. It cannot establish the equipment’s actual status or the impact on any passenger.

[Plan and labels fixed in Git before the first run](https://github.com/SaiManas2106/detour-loop/commit/3a686b4) · [Source selection](update-plan.md) · [First readings](../data/relations/update-readings.json) · [Offline recount](../tools/update_audit.py)

## What held up across edits

We checked 110 later descriptions of 88 MBTA alerts. These were absent from the first-copy descriptions after the selection screen. **Both releases found all 51 passenger links** in 32 revisions of 27 alerts. Neither returned an extra. The table counts a lift once per role per revision. Rows overlap and must never be added.

| Selection | Revisions | Passenger links, both versions | Earlier closed IDs | Frozen closed IDs |
|---|---:|---:|---:|---:|
| All retained updates | 110 | 51/51 | 97/121 | 100/121 |
| First retained per alert | 88 | 39/39 | 85/91 | 87/91 |
| First per masked pattern | 109 | 50/50 | 96/120 | 99/120 |
| Stricter overlap screen | 71 | 25/25 | 70/73 | 72/73 |

No extra IDs in either role or lost correct links between releases. Across all revisions, closed-ID recall was **82.6%** for the frozen reader and 80.2% for the earlier reader. The stricter screen removed 26 revisions sharing alert IDs with the first study and three whose descriptions occurred in prior passages. It then kept at most one per alert and masked pattern. Eighteen of the 71 remaining alerts contained numbered passenger directions.

**This is Boston evidence.** The extra wording does not establish [95% precision at unfamiliar agencies](numbered-validation.md). The labels are AI-assisted. Even treating the 51 predictions as independent successes would give a one-sided 95% exact lower limit of only 94.3%. The actual observations share an operator, events and language, so that calculation only illustrates sample size.

## Does a warning survive a rewrite?

A follow-up after scoring compared 22 pairs of consecutive retained revisions within alerts. These are source edits with the same reader. All nine passenger links that stayed in the references were found on both sides. Of 30 closed links that stayed, 13 were detected twice, 16 missed twice and one disappeared from the reader’s output.

![Porter alert 684720. The specific warning on a draft using lift 983 turned into a general hold after five minutes and 51 seconds. Both versions still named 983 as closed.](porter-review.svg)

| Porter alert 684720 on 17 December 2025, UTC | Closed in the text | Specific warnings on one-ID drafts |
|---|---|---|
| 04:48:37 | 983 and 987 | 983 and 987 |
| 04:54:28 | 983 and 987 | 987 only. Draft 983 still held for review. |

The later version described a second closed lift with its number in parentheses. Both versions’ structured facility key was 987. An editor checking only that key could overlook the other closure. The revisions changed more than punctuation, so this comparison cannot isolate a single cause.

Nineteen of the 21 missed closed links came from nine revisions of Ruggles alert 338973, which put the affected IDs in a list. The other two came from the parenthesized second closures in Porter alerts 682703 and 684720. A missing warning after an edit is **no evidence of reopening**. Check the revised passage and the prior decision together.

## What an editor would see

We tried one constructed `Use lift {ID}.` draft per distinct ID in each original revision. One 1,789-character notice exceeded the short editor’s limit and had no reference ID. It stayed in the extraction results. The 171 comparisons below cover all 172 role links because 858 plays both roles in a single revision.

| ID in the source | Specific closure warning | General hold only | Total drafts |
|---|---:|---:|---:|
| Closed only | 99 | 21 | 120 |
| Both recommended and closed | 1 | 0 | 1 |
| Recommended only | 0 | 50 | 50 |

The warning identified the right closed lift in 100 of 121 relevant drafts. It never marked a passenger-only lift as closed. **All 171 drafts still required review.** A short draft may omit a necessary route, condition or second lift. The experiment demonstrates where a specific warning gives the editor a reason to investigate. It measures neither publication accuracy nor time saved. Compare [49 draft probes on other formats](identity-audit.md) and the [separate human timing study](timed-review.md).

## Reproduce

Run `python -B tools/update_audit.py` from the repository root. No network or credentials are needed to verify the committed results. The [tests](../tests/test_update_audit.py) check the distinction between release regressions and changes across source revisions.

To repeat inference locally with the matching [MassDOT archive](https://performancedata.mbta.com/) and DuckDB installed, run the commands below. The first command checks an existing capture or writes a local one. The second verifies passage digests before running either version. For the original 1,609-passage comparison archive, add `--history` to recheck the overlap flags.

```sh
python -B tools/update_wording.py /path/to/LAMP_RT_ALERTS.parquet
python -B tools/update_audit.py --captures artifacts
```

[MBTA field definitions](https://github.com/mbta/lamp/blob/main/Data_Dictionary.md#lamp_rt_alerts) · [Data provided by MassDOT](https://performancedata.mbta.com/lamp/tableau/alerts/LAMP_RT_ALERTS.parquet)
