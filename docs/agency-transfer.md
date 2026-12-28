# Can an offline model find the right elevator in an outage notice?

**28 December 2026.** The [frozen layout reader](https://github.com/SaiManas2106/detour-loop/commit/c31b2529aa1e9f9b17c2ce2ebecac25e4b39f8ee) found five of five alternatives without a false alarm in five elevator outage or restricted-access notices from four previously untested publishers. Only two notices contained alternatives. The result meets the target on this sample. It cannot establish 95% precision at another agency. No new transit agency with a qualifying positive was available for this last version. Keep an editor in control.

## The last independent comparison

We tested text passages, including the English text of detour maps. Two additional passages concern an entrance and a closed library area. The entrance notice contains another named alternative. [Locked inputs](../data/layout-lock.json) · [First predictions, original links and retests](../data/layout-transfer.json)

| New publisher and primary source | What the editor should find | Layout result |
|---|---|---|
| University of Ottawa, [Morisset outage](https://www.uottawa.ca/about-us/sites/g/files/bhrskd336/files/2025-09/Morisset_Alternate%20route%20level%200%20%26%202_Sept%2015.pdf#page=2) | Elevators 1 and 2. Exclude the destination level. | Both |
| Dunwoody Village, [lobby repair](https://www.dunwoody.org/wp-content/uploads/2025/03/CEO-Update-2.14.2025.pdf#page=2) | Elevators 7, 16 and 11. Keep the scooter-specific instruction with the source. | All three. The original model also returned broken elevator 9. |
| University of Ottawa, [Simard garage access](https://www.uottawa.ca/about-us/sites/g/files/bhrskd336/files/2026-02/Elevator%20Closure%20in%20Simard.pdf#page=2) | The suggested elevators have building names only | No ID |
| University of Texas Medical Branch, [second-floor restriction](https://www.utmb.edu/construction/article/construction-news/2024/06/05/john-sealy-corridor-closure) | Exclude detour waypoints and floor numbers | No ID |
| Institute of Science Tokyo, [library work](https://www.libra.titech.ac.jp/en/info/news/20260122) | The other elevator is described by location | No ID |
| Lingnan University, [entrance relocation](https://www.library.ln.edu.hk/index.php/en/about/news/as-renovation201210) and [zone closure](https://www.library.ln.edu.hk/index.php/en/about/news/closure-2f-zone-maintenance) | Lift 9 in the first notice only | Both correct. Separate access interruptions. |

| Model on identical five elevator passages | Correct | Extra | Missed | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| Original fitted reader | 5 | 1 | 0 | 83.3% | 100% |
| Per-mention reader | 5 | 1 | 0 | 83.3% | 100% |
| Structured reader | 5 | 0 | 0 | 100% | 100% |
| Group reader | 5 | 0 | 0 | 100% | 100% |
| **Layout reader** | **5** | **0** | **0** | **100%** | **100%** |

The last three models tied here. No correct link was lost against any of the four predecessors. All seven fresh passages together yielded 6 correct, 0 extra and 0 missed, with identical scores when keeping the first passage per normalized template. The five-ID precision interval is 56.6% to 100% using a descriptive 95% Wilson interval. The IDs are clustered in just two documents. The usual independent-observation assumption is weak. The evaluation counts distinct IDs per notice. It cannot confirm safe travel.

## What went wrong in earlier tests

Each row is the first test for that particular version. The samples differ. The changing scores cannot measure improvement on their own. All earlier material became development data for later changes.

| Frozen version and records | New passages | Publishers | Correct | Extra | Missed | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Per mention](../data/agency-transfer.json) | 71 | 18 | 23 | 5 | 62 | 82.1% | 27.1% |
| [Structured](../data/structured-transfer.json) | 29 | 10 | 25 | 12 | 4 | 67.6% | 86.2% |
| [Groups](../data/group-transfer.json) | 24 | 9 | 8 | 2 | 12 | 80.0% | 40.0% |
| [Layout](../data/layout-transfer.json) | 7 | 5 | 6 | 0 | 0 | 100% | 100% |

Across 131 new passages from 42 publishers, 78 contained a named substitute or intermediate lift. Counting elevator failures, planned work and access restrictions separately from seven other interruptions leaves 124 passages, 73 positive, with 130 references. Two additional Milan passages came from a familiar operator. Search deliberately favored alternatives. A reference can occur in multiple documents. Some rows come from the same PDF, archive or station feed. Distinct passages do not imply independent events.

- **[First plan](agency-transfer-plan.md).** The per-mention model lost 14 correct links from six rows of one publisher's table. It found 23 versus the original 32 on the same passages. The earlier and revised local Llama 3.2 3B prompts found 5 and 23 with 1 and 10 extras, respectively. Neither Llama version reached the goal. The run used pinned offline Q4_K_M weights, zero cloud requests and no failed responses. A collector signaled the possibility of number words before the first freeze. The evaluation texts were withheld. This weakens format blindness in that round.
- **[Table plan](structured-plan.md).** The new reader connected column headers to cell values and retained compound codes. The next set included [maintenance sequences](https://ptcondo.com/annual-elevator-safety-testing/) and [printed ranges](https://library.mcmaster.ca/alerts/elevator-4-out-service). The model lost no prior correct link but produced four more extras than the original. Expanding range labels into individual cars for a sensitivity check gave 28 correct, 9 extra and 12 missed. The main score retains each printed group as one reference.
- **[Group plan](range-plan.md).** All ten alternatives in the [Milan operator's snapshot](https://isb.atm.it/accessibile) were missed, including one substitute for a stairlift. Nine were associated with passenger elevator disruptions. The model also lost two correct hospital IDs. The 22 elevator-related cases yielded 7 correct, 2 extra and 11 missed. The remaining two concern a stairlift and entrance work. This was the last first reading at a new transport operator.
- **[Layout plan](layout-plan.md).** The reader learned to consider headings and equipment status on the same movement. It recovered 2 of 2 alternatives at two additional Milan stations, Centrale FS and Zara, with no extras. All four prior readers missed both. Treat this as a check of a familiar format. No independent new transport source with identified substitutes was found in the last search.

## Audit boundaries

The layout model uses a lexical candidate detector and fitted logistic weights for prose and status tables. The scoring inputs contain the text only. No publisher feature, online lookup, desk rule decision, model vote from a different reader or label fallback enters the prediction. Training uses 1,717 prose records including pre-existing material, plus 540 authored table examples. Those table examples are excluded from all evaluation counts. The earlier 61 passages and the first three new sets were used to design features, training contrasts and tests. The last model recovered all 166 references on these 185 **known** passages, with zero extras. This is a regression result.

Two AI readings were compared before inference. No independent human labels or physical inspections were obtained. The primary label includes passenger alternatives and explicitly directed intermediate lifts, excluding equipment merely reported in service on an unaffected leg. Eight Milan cases had a broader second reading. On the 24-case **retest**, including working lifts on unaffected movements would change 20 correct and 0 missed into 20 correct and 8 missed. Earlier disagreements concerned freight-only elevators, building codes and four ranges. The [first](../data/agency-lock.json), [second](../data/structured-lock.json) and [third](../data/group-lock.json) locks document the choices.

A new publisher is a publisher previously absent from this project's retained studies, identified by organization, host and manual review. A previously studied University of Texas health institution in San Antonio is a different publisher from the medical branch in Galveston. Omitting that negative control leaves the final precision and recall unchanged. Text overlap checks ignore case and punctuation. They cannot rule out every syndicated variant or exposure during the base model's pretraining. Some historical material was verified in indexed first-party documents. Live pages can change. One normalized-template check replaces equipment tokens and numbers. It still treats changes in words and places as distinct, so the Milan layout remains one correlated source.

## Run locally

From the repository root in PowerShell, this invented exercise should return 07 and 16.

```powershell
"Lift 9 is unavailable. Use elevators 07 and 16 instead." | python -B tools/read_outage.py --model layout
python -B tools/train_layout.py
python -B tools/layout_transfer.py
python -B tools/verify.py
```

The first command reports normalized IDs, exact source forms and zero-based, end-exclusive character positions. Scores describe how the model reads the notice. They cannot establish safety. The earlier readers remain available as `linear`, `mention-linear`, `structured`, `groups`, `llama` and `mention-llama`. Only the two Llama commands require the pinned local runtime. The desk is unchanged.

The public checks rebuild the weights, recompute scores, compare baselines and verify recorded evidence. Add `--inputs` to an individual study script for a private replay with retained passages. This requires the local captures. Full source text and contacts are excluded from the repository. Public notices are linked and hashed so reviewers can trace them, although changing pages prevent guaranteed recovery.

The next useful test is a locked set of positive transit notices from multiple additional operators, with independent human adjudication of each journey leg. No selection based on current scores. Require at least 95% precision and preservation of each correct prior ID.
