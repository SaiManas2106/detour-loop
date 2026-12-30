# Can an editor tell which lift needs checking after a rewrite?

Lock the references and the following measurements before either reader runs. The [Porter case](update-audit.md) prompted this design and is a development example. Keep the [new-operator decision](numbered-validation.md) separate. No thresholds, weights, extraction logic or routing decisions change.

## Cohort

Data provided by MassDOT through [MBTA LAMP](https://performancedata.mbta.com/). [Alert field definitions](https://github.com/mbta/lamp/blob/main/Data_Dictionary.md#lamp_rt_alerts) · [Local selection](../tools/change_sources.py) · [References](../data/relations/change-labels.json)

Use the same pinned snapshot and date bounds as the [previous study](update-plan.md). Group the elevator closure feed by alert and modification time. Retain every alert with at least two distinct heading and description combinations. Reject ambiguous timestamps or multiple simultaneous facility keys. Collapse only consecutive identical heading, description and facility tuples. Retain empty bodies. No truncation or filtering by recognition.

Of 384 alerts with wording changes, 130 have no six- or seven-digit ID match anywhere in the top-level and relations JSON data at [68e84b9](https://github.com/SaiManas2106/detour-loop/commit/68e84b9). This conservative screen can exclude unrelated numbers and does not guarantee novel wording. Preserve all 276 versions. Flag prior matches against 1,719 archived texts and earlier source fields for normalized full text, number-masked full pattern or a body contained in an older text. Report the first member per pattern and the first unflagged member per alert and pattern in file order. Do not select by result or merge with previous rounds.

AI-assisted reading of the heading and description in English. Count each explicitly recommended lift once per revision, including alternatives and intermediate steps. Count each lift reported unavailable once, including a named lift attributed to a power outage. Exclude restored equipment, escalators, distances, addresses, platforms, route numbers and equipment known only from the feed. A feed key is used only to detect changes of identity. Never treat it as the number printed for riders.

## Evaluation

1. Compare both [frozen versions](../tools/frozen_operators.py) on the same passages. Count correct, extra, missed and lost links, precision and recall separately for passenger and affected IDs. No dropped correct link is acceptable for the passenger target. An empty denominator is undefined.
2. On pairs of successive retained versions, distinguish an identity change from a wording change. An identity change forces a full check. Do not transfer numbers between identities. For other pairs, count each affected ID still in the references that the current reader no longer detects. Separate a newly lost warning from one already absent earlier. Count a previously detected ID that disappears from the reading as a historical question, never a current closure. Report questions where the new reference no longer names that closure and any other unsupported questions separately. Record passenger changes separately.
3. Compare to the existing general reread on text changes. Count which reviews gain a specific question. No automated clearance. Do not trade safety checks for fewer tasks. Measure missed and extra questions as well as examples helped. Keep historical hints out of precision and recall. Reproduce the earlier Porter comparison separately.
4. Exercise sequences of additions, omissions, reversals, conflicting roles, repeated omissions, timestamp ties, scope changes, restored notices, digit substitutions and unrelated IDs. These constructed checks test the review logic only. Report them separately from field results.

A new alert key does not make Boston an unfamiliar operator. This is a test of another slice of an existing archive. The inputs have no independent human adjudication. Actual edits, travel and review time are outside this calculation.
