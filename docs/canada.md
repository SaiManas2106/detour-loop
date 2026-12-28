# Canadian elevator notices

The [frozen reader](https://github.com/SaiManas2106/detour-loop/commit/c33f8f40fa56fdc9fbe03ca8b78e74b1f842599a) raised **no false alarms across seven official passages**. None specified an alternative elevator ID, so precision and recall are unmeasured on these sources. The only numbered detour comes from a third-party excerpt and is scored separately.

| First pass | Exact ID sets | Correct IDs | Extra | Missed | Controls with false alarms |
|---|---:|---:|---:|---:|---:|
| TransLink, unnumbered elevator alternatives | 3/3 | 0 | 0 | 0 | 0/3 |
| TransLink, bus or street detours | 3/3 | 0 | 0 | 0 | 0/3 |
| GO Transit, closure | 1/1 | 0 | 0 | 0 | 0/1 |
| Third-party excerpts attributed to OC Transpo | 2/2 | 2 | 0 | 0 | 0/1 |

## What the sources establish

The six [TransLink sections](https://www.translink.ca/plans-and-projects/projects/maintenance-and-upgrade-program/rail-projects/elevator-and-escalator-replacement) share a page and similar wording. Surrey Central, Columbia and King George identify an elevator by location or platform. Patterson, 29th Avenue and Burrard give other routes. Bus, stop, bay and platform numbers cannot supply an equipment ID. The [GO Transit excerpt at Rouge Hill](https://www.gotransit.com/en/the-future-and-go/construction-notices/rouge-hill-go) names the closed elevator only.

The two indexed Otranspo excerpts have **lower confidence**. We did not independently verify them against the original OC Transpo feed. The [Rideau excerpt](https://otranspo.ca/en/alerts/31e34265b6dbef9df7e342ca8c0b1e7e) contains two steps, using `03` and then `01`. The score covers only this passage. The [South Keys excerpt](https://otranspo.ca/en/alerts/a0818643aa858c4bfbbd2edea847611d) identifies `38` as closed. Precision and recall on the indexed excerpts were both 2/2, each with a descriptive 95% Wilson interval of 34.24% to 100%. Both IDs come from one instruction, which limits the usefulness of that interval.

## How to verify the result

Following the [comparison plan](unfamiliar-drafts.md#new-real-notices), two AI readings agreed on all nine expected ID sets before scoring. The second reading used copies without labels or predictions. The labels have no recorded human or agency validation. The reader received passage text alone. We counted each distinct ID recommended to a passenger, preserving leading zeros. These results establish neither current service status nor overlapping outages.

The [first-pass report](../data/canada-first.json) records the [previous operator study](operator-results.md) grammar under `baseline` and the frozen current reader under `revised`. Both returned the same sets, with zero previously correct IDs lost. Python and the browser agreed on each ID and its position in the text. No rules changed for this test.

Run `python -B tools/canada.py` from the repository root to verify the report digest and recompute scores from stored predictions. The [replay script](../tools/canada.py) also supports `python -B tools/canada.py --inputs` with Node.js and the original local files in `artifacts/step8operator/`. The snapshots stay outside the repository. Public pages may change.

SHA-256 covers the exact bytes of each retained input file and the UTF-8 text of each passage as scored, including the whitespace normalization applied when collecting the TransLink sections. Reader and report hashes use LF line endings.
