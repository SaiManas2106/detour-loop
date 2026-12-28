# Which elevator notices should an editor revisit first?

## Protocol fixed before validation or test scoring · 28 December 2026

**Target.** At the creation of a new MBTA elevator closure alert, estimate whether a new version of its heading or description will appear in the archive in the next 60 minutes. Collapse whitespace and ignore case. Do not count simple withdrawals, changes only to dates in structured fields or a repeat of identical words. A changed date in the visible wording does count. This is a forecast about published language, with no inference about equipment, accessibility or restoration. An absent archive revision does not prove that the wording stayed unchanged everywhere.

**Input and cohort.** Use only initial versions with a unique, numbered elevator, a matching structured ID, a usable period start and a modified time equal to creation. Consider the latest revision of other notices visible at that instant, including the same second. For context, retain only active or open notices published in the preceding two hours. An observed concurrent warning that names the first elevator or points to a different currently listed elevator is a possible signal. Timing is a proxy for publication. Later edits, actual elapsed durations, future closures, station names, equipment IDs and calendar years are excluded from the feature vector. Only the outcome label looks forward. Archive duplicates are grouped by alert and version.

**Split and learning.** Use UTC creation time, group all versions of an alert together and omit one hour before each split ends. Fit once through 2023 on the available archive from 2019. Inspect 2024 as a validation slice with no retuning. Measure 2025 and January through November 2026 separately. Exclude December 2026 from this experiment. Prior archive studies on this project used other years and different labels. These time splits test this prediction task within one agency. Neither station nor wording overlap is prohibited.

**Baselines.** Compare a fixed training prevalence, a timing-only regularized logistic model and a full model with the same timing indicators plus initial wording and nearby elevator notices. Use binary features. Minimize logistic loss with a fixed L2 penalty of 2 on slopes, leaving the intercept unpenalized. Use no hyperparameter search. The split and settings remain unchanged regardless of the results.

**Evaluation.** Report sample size, changed messages, training and later prevalence, mean squared probability error (Brier score, lower is better), rank discrimination with half credit for ties, calibration bins and review yield. For an illustrative priority queue, flag scores at or above 5% only if at least 20 training examples shared the same three coarse context indicators. Otherwise abstain from assigning priority. Evaluate all raw scores for discrimination and calibration even when the queue abstains. Compare the number of messages inspected and the fraction of changes captured. A low score must never suppress a known conflict. No automated publishing, guarantee or assertion that an unchanged notice is safe.

**Example selection.** Use the first eligible 2025 alert in chronological order with a reciprocal lift reference to another recent notice. If absent, select the first with a one-way reference to a recent notice, then the first eligible alert. Do not condition selection on its outcome.

**Source.** Data provided by **MassDOT** through [MBTA LAMP](https://performancedata.mbta.com/). Independent historical study. See the [archive notes](sources.md), [field definitions](https://github.com/mbta/lamp/blob/main/Data_Dictionary.md#lamp_rt_alerts) and [developer agreement](https://cdn.mbta.com/sites/default/files/2023-08/mbta-massdot-develop-license-agreement.pdf). No agency endorsement, travel guidance or service guarantee.

## First measurement

**Keep the model experimental.** Its ranking was better than the timing-only baseline in both test slices. Its probabilities were worse than that baseline on both. The fixed priority rule missed most changes. No production decision, hold or release uses these forecasts.

| UTC period | Eligible | Wording changes | Brier, training rate | Brier, timing | Brier, context | AUC, timing | AUC, context |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2019–2023 fit | 7,019 | 101 | .01418 | .01362 | .01329 | .646 | .757 |
| 2024 validation | 988 | 24 | .02380 | .02319 | .02160 | .659 | .767 |
| 2025 test | 405 | 4 | .00980 | .01085 | .01192 | .605 | .618 |
| Jan–Nov 2026 test | 1,721 | 23 | .01319 | .01313 | .01339 | .588 | .722 |

In 2026 the timing rule selected 114 notices and captured six changes. The context rule selected 79 and captured three. Of 78 forecasts between 5% and 20%, the mean estimate was 9.1% and only three changed, approximately 3.8%. In 2025 the context rule selected 104 notices and captured one change. The timing rule selected 152 and captured two. AUC measures the chance that a randomly selected changed notice ranks higher than an unchanged one, counting ties as half. It does not measure calibration. Only four positive examples in 2025 make comparisons especially unstable. Notices can describe the same incident.

**Coverage and drift.** The denominator is all distinct elevator closure IDs in the source with creation in the indicated period and an observed version before December 2026. There were 7,190 in training, 2,059 in validation, 2,179 in 2025 and 2,273 in January–November 2026. In 2025, 1,760 first appeared one to 59 seconds after creation. They failed the exact-creation rule. The same timing gap affected 521 in the 2026 slice. Coverage changed from 18.6% to 75.7% between these two tests. The sample is highly selective. No cutoffs were relaxed after measuring this. December remains unused.

**Illustration.** Archived alert 641744 appeared May 5, 2025 at 11:46:47 UTC. The heading and related notice formed a scheduled/reciprocal context with zero comparable training examples. The queue abstained. No wording change was observed in the next hour. Abstention is not an accurate negative prediction.

## Reproduce or inspect a local example

Run `python -B tools/forecast.py` from the project root. It checks a digest of the [anonymous grouped counts and public example](../data/forecast.json), learns both logistic models again and recomputes all metrics. The fixed score is the training fraction changed. The timing baseline uses the first four binary features in the record. The full model uses every feature in record order. The log odds are the intercept plus the sum of coefficients corresponding to positive feature flags. Training counts use the same three flags for every priority gate, namely scheduled, outgoing reference and incoming reference.

Run `python -B tools/forecast.py --archive /local/alerts.parquet` with DuckDB installed to validate extraction against the frozen archive described in [source notes](sources.md). The feature reader looks only for explicit elevator numbers in descriptions. A number match in a warning can count as a statistical signal. It is not proof of an instruction. Context considers the most recent versions of IDs observed as elevator closures at creation. Unknown ends can enter that context for two hours. Revisions at the exact same instant are visible together. A tie with conflicting first rows excludes the ID from scoring. Later changes are compared through the inclusive 60-minute endpoint, stopping at a withdrawal. The label requires a nonempty new heading.

For a new offline example, save this invented input as `case.json` and run `python -B tools/forecast.py --predict case.json`. Use Unix seconds UTC. Supply the available two-hour context in `neighbors` using the same structure as `initial`. Only claim complete context when it is available. If absent or false, the CLI abstains.

```json
{
  "initial": {
    "id": 101, "created": 1746460000, "modified": 1746460000,
    "closed": null, "kind": "ELEVATOR_CLOSURE", "lift": "401",
    "start": 1746459980, "end": null,
    "header": "Example Elevator 401 unavailable due to maintenance.",
    "text": "Use elevator 402."
  },
  "neighbors": [],
  "context_complete": true
}
```

The timing-only and training-rate fields are descriptive comparisons. A score accompanies the experimental priority for inspection even on a sparse context. Treat `abstain` and `unranked` as no recommendation. Never defer a known conflict based on this study.
