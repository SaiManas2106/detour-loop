# Which lift can the editor name, and under what conditions?

[Study plan](evidence-trial-plan.md) · [Sources and labels](instruction-sources.md) · [Initial predictions](../data/assistance-scope-results.json) · [Development retest](../data/assistance-scope-retest.json) · [Private exercise](evidence-trial.md)

**December 29, 2026. The improvement on familiar examples did not transfer to the new sample.** Both frozen versions produced the same readings for all 22 new passages. The two new transit operators with outage announcements did not name numbered passenger alternatives. That leaves the 95% transit precision target and recall preservation on such alternatives untested.

## What changed before collection

We [froze the reader](https://github.com/SaiManas2106/detour-loop/commit/b88ff0a), then [registered the sources and expected readings](https://github.com/SaiManas2106/detour-loop/commit/d120857). Fitted weights and retrieval stayed fixed. The previous shipped version already filtered likely delivery and maintenance references. The revision added support for a ride inside parentheses with a floor destination, parallel lift headings with explicit instructions, and some dependencies on arrival mode, origin or need. It keeps the printed text and offsets for human review.

Results below use the [18 familiar passages](paragraphs.md) for development. Each distinct passenger ID counts once per passage. A complete list has all expected IDs and no extra IDs, measured on passages with at least one target. A conditional hold means the reader asks the editor to review a restriction. It does not certify the correct assignment or actual access.

| Development only | Correct | Extra | Missed | Complete lists | Conditional holds | False holds |
|---|---:|---:|---:|---:|---:|---:|
| Previous raw reader | 18 | 4 | 3 | 8/12 | 2/9 | 0 |
| Previous shipped reader | 18 | 0 | 3 | 10/12 | 2/9 | 0 |
| Frozen revision | 21 | 0 | 0 | 12/12 | 7/9 | 0 |

All three warned on only one of three unavailable IDs. Flagging possible work cannot establish an outage. The shipped and revised readings agreed on 1,021 earlier texts from 114 local files and on six sets of controls. Both found 188 correct IDs and gave 132 warnings in the historical Boston comparison.

## First reading of unfamiliar sources

We screened for known operators and related networks, repeated publishers, matching passages and number templates. The labels are project judgments made with AI assistance. The sample was selected to find difficult cases and has no independent human annotation. A direct page was opened at collection. An indexed passage can have incomplete text or errors in an extracted diagram.

| Sample | Passages | Correct | Extra | Missed | Complete lists | Conditional holds |
|---|---:|---:|---:|---:|---:|---:|
| New publishers, pooled | 20 | 12 | 1 | 4 | 6/10 | 1/12 |
| Direct pages only | 13 | 11 | 1 | 1 | 5/7 | 0/7 |
| Indexed passages only | 7 | 1 | 0 | 3 | 1/3 | 1/5 |
| New operators' outage announcements | 2 | 0 | 0 | 0 | — | 0/1 |
| New venues and guides with numbered passenger IDs | 9 | 12 | 1 | 2 | 6/9 | 1/6 |
| Related operators excluded from new publishers | 2 | 0 | 0 | 0 | — | 0/2 |

The direct and indexed rows partition the first row. The next two rows overlap those groups. No false conditional holds were observed. One of 14 expected conditions across the 22 passages triggered a hold.

- **Transit.** [West Midlands Metro](https://www.westmidlandsmetro.com/maps/service-status/) and [West Midlands Trains](https://news.wmtrains.co.uk/pressreleases/passengers-advised-of-major-works-to-install-new-lifts-at-watford-junction-2931828.pdf#page=2) supplied the two announcements. No platform number became a passenger lift ID. The reader missed a condition on the Watford guidance. Neither precision nor recall has a denominator here.
- **Numbered directions.** Precision was 12/13 (92.3%) and recall was 12/14 (85.7%). A [garage sign](https://tilia.law/en/directions) produced the extra suggestion. The reader missed lift 6 among several units in [Osaka](https://osc-clinic.com/access/parking) and lift 4 in [a Korean festival guide](https://kpsff.com/sub/place) where the exit bears the same number. Only six lists were fully correct. The sole extra came from one publisher. These ratios are sensitive to individual examples.
- **Pooled.** Precision was 12/13 (92.3%) and recall was 12/16 (75%). The two additional misses were provisional letter labels O and R on an [indexed Tobu map](instruction-sources.md). The reader also failed to warn about P and Y. The original PDF could not be visually confirmed. Keep that map out of the numbered comparison. On direct pages alone precision and recall were both 11/12 (91.7%).

An initial evidence check rejected the joined key `F2F3` for the printed sign `F2-F3`. We [fixed the scorer](https://github.com/SaiManas2106/detour-loop/commit/70c424c) to retain that false suggestion and checked that numeric compounds stay separate. We did not change the predictions or discard the passage.

## Changes after scoring

The local desk [now withholds sign codes and checks access requirements](https://github.com/SaiManas2106/detour-loop/commit/ee8c731). In the garage passage it kept lift 2 and showed the sign for review. In the [Parkwood directions](https://www.sjhc.london.on.ca/parkwood-institute-mental-health-care-building-directions-to-all-program-and-services) it kept lifts 8 and 9 and highlighted the swipe requirement. The later safeguards changed those two readings and none of 1,039 older texts from 115 files. These are repairs on seen cases. The original test remains unchanged.

[54 fictional variations](../tools/scope_stress.py) combine two instructions, three ID formats and nine contexts. The first repair still missed unquoted signs, waivers and restrictions in a following sentence. The local reader now recognizes explicit access wording on a plain sign, checks a requirement referring to “this lift” immediately after a single instruction, and isolates an explicit credential waiver in a standalone command. A separate sentence about parking must not restrict the lift. The tests include exclusions and ambiguous cases.

| Scripted regression only | Frozen | After safeguards |
|---|---:|---:|
| Exact ID list | 39/54 | 54/54 |
| Required conditional holds | 0/24 | 24/24 |
| False conditional holds | 0/30 | 0/30 |

The variations reuse templates and informed the repairs. They cannot establish accuracy on new writing. Time exceptions, a requirement separated by a paragraph and access rules governing several different lifts still need manual interpretation. Do not copy a suggestion without reading the full source.

## Reproduce

Run `python -B tools/scope_check.py` for development and `python -B tools/scope_check.py --fresh` to rescore the saved first predictions. Run `python -B tools/scope_stress.py` to evaluate the current code on the fictional variations. The repository contains source links, passage hashes, decisions and spans. Replaying full passages with `--captures` requires the private local snapshots. Current pages may have changed.

For the next evaluation, keep all 22 passages in development, freeze again before collection and seek independent operators with explicit alternative lift IDs. Prioritize conditional instructions that change which step a passenger may use. A second reader should label the underlying text without seeing predictions. Measure actual [editor decisions](evidence-trial.md) separately from extraction accuracy.
