# Would you reuse the direction to lift 858?

An editor receives the body of a historical notice for Tufts Medical Center station. It offers a shuttle option. It also suggests taking elevator **858** to reach another platform.

The draft on your desk says **Use lift 858.** The reader found the same number in the notice. Should you keep that line?

<details>
<summary><strong>Reveal the missing heading and the editor’s decision</strong></summary>

The heading identifies **858 as unavailable for maintenance**. The body recommends that same number. Hold the instruction and check the conflict with the issuer. The shuttle is a separate option to verify. The wording alone cannot establish what was operating.

| What reached the desk | Passenger ID found | Closure ID found | Result for the same draft |
|---|---|---|---|
| Body only | 858 | None | General review, no closure warning |
| Heading only | None | 858 | Specific warning, recommendation absent |
| Heading and body | 858 | 858 | Specific warning and a conflict inside the notice |

The frozen reader reproduced all three decisions on [MBTA alert 533160](update-audit.md), revised 31 October 2023 at 19:23:46 UTC. The descriptions here are paraphrased. The input used the archived wording and the short draft was constructed.

</details>

## What changed across a whole set of revisions?

**Keeping the heading preserved 96 specific warnings** that disappeared when the body was copied alone. The body-only reader still found all 51 numbered passenger links. Measuring only the recommendations would have hidden the loss.

The [plan was fixed before these trials](https://github.com/SaiManas2106/detour-loop/commit/a35230c). We took the same 110 historical revisions of 88 alerts and kept the full-source references as the comparison in every row. Each reference is one revision, ID and role. Of 171 single-ID drafts, 121 refer to a closure and 50 only to a recommendation. One ID in one revision has both roles. We counted that draft once.

| Input to the frozen reader | Correct passenger links out of 51 | Correct closure links out of 121 | Specific warnings | General holds only |
|---|---:|---:|---:|---:|
| Original heading and body | 51 | 100 | 100 | 71 |
| Both on one line | 51 | 100 | 100 | 71 |
| Heading alone | 0 | 97 | 97 | 74 |
| Body alone | 51 | 4 | 4 | 167 |

No extra IDs, new warnings, warnings against passenger-only IDs or unheld drafts occurred in these four conditions. All 171 draft comparisons were available in each condition. One long source had no reference ID, so it remains in the reading results with no draft. A general hold leaves the editor to establish why the direction needs checking.

**Where did the 96 go?** In 95 cases the number itself was absent in the body. In the remaining case, 858 survived as a recommendation. Joining both fields with a space preserved every original role decision and draft outcome here. Other layouts may behave differently.

**What about repeats?** Taking only the first retained revision per alert leaves 88 passages and 129 drafts. Body-only copies still preserved all 39 passenger links but lost 84 of the 87 specific warnings. The heading alone retained 85 warnings and no passenger links. This is a sensitivity check on the same operator.

**What did the earlier release do?** Of 121 closure links it recovered 97 on original and single-line copies, 96 from headings and one from bodies alone. Both releases retained the same passenger links in every condition. The frozen reader still missed 21 closure links on complete inputs. The [revision investigation](update-audit.md) traces most of those misses to lists in one recurring notice.

## Decision for a bulletin desk

Keep the title and directions together when passing an alert between tools. If either is missing, retrieve the complete notice before reusing a numbered instruction. When a conflict appears, isolate the disputed line so the editor can check it without losing sight of other options.

This is a controlled copying experiment at one familiar operator. The variants simulate field loss. No observation here measures how often staff omit fields, how much time they save, or the condition of a real lift. [The direct test on unfamiliar operators](numbered-validation.md) remains separate.

## Verify

Run `python -B tools/field_loss.py` to check the reader fingerprint and recount the [paired observations](../data/relations/field-loss.json) with the [original readings](../data/relations/update-readings.json). With the matching local source archive, add `--captures artifacts` to reconstruct the four inputs per revision and rerun both readers and the desk. The [tests](../tests/test_field_loss.py) include the two-role case and separate gains from losses. The public records contain no archived notice bodies.

Data provided by **MassDOT** through [MBTA LAMP](https://performancedata.mbta.com/). [Selection and source terms](update-plan.md) · [When the other feed loses the heading codes](closure-trace.md) · [New campus and Toronto results](copy-results.md)
