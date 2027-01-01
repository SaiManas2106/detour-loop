# Can the reader detect a missing answer without losing an indirect one?

[The last two filters](fact-review.md) dropped valid replies. Test a [local model](../sufficiency.py) that assesses each passage independently using five existing model signals, answer form, overlap and the presence of the requested detail. It has no access to the site, page order, removed passages, source rank, editor choices or other candidate scores. The decision layer compares with [the same earlier reader](../answer_form.py) as in those experiments.

## Development only

[Reproduce the regularized logistic fit](../tools/fit_sufficiency.py) using `python -B tools/fit_sufficiency.py`. Six batches with all five signals gave 458 questions. Apply the previously disclosed alternate labels, drop uncertain training examples and fit on 1,340 labeled passages. Source text stays local. The [numeric matrix](../data/sufficiency-fit.json) includes the old decisions separately for comparison only. One row per question, three passages per row.

We explored several operating points on earlier questions. A score below −1.5 alone withheld two correct indirect answers across three overlapping settings. The chosen rule withholds an existing suggestion for a margin below −log(9), or for an unverified detail combined with a negative margin and a scaled inference signal below 0.5. If every passage falls below −log(19), request evidence. Do not select another passage or reverse a request. Scores are margins, not probabilities. This method cannot increase correct suggestions. It can recover missing requests.

Refitting while holding each batch out in turn removed 25 insufficient selections, lost zero valid ones and added 11 correct requests across those dependent settings. Thresholds used these results, so they cannot prove generalization. All 677 questions in the previous eight samples are excluded from testing.

## Prospective test

Freeze the model, decision and exclusion rules before searching. Take the first ten qualifying new English passenger FAQ sites across transport modes with the [existing sampling](../tools/independent_panel.py) and [extended archive](../tools/sufficiency_history.py). Screen 262 domains, 2,793 signatures and 2,139 earlier questions for wording and near repeats. Log exclusions. Commit hashes, sources, [project judgments](booking-plan.md), indirect tags and scoring code before inference. No threshold or key changes on this test. Project novelty does not rule out model pretraining or similar operators.

Use the same [paired protocol and release conditions](fact-plan.md). Report with and without the posted answer, three passages separately, both ID orders, site omissions and every change. Count any lost indirect answer separately and require none. No lost correct suggestion or correct request in any setting. Both suggestion precision and explicit request precision must reach 95% before rounding across the two paired settings, with fewer unsupported suggestions on clear gaps after withdrawal. Uncertain suggestions count against precision. Zero denominators fail. A quiet abstention never counts as finding a gap. Keep this optional until validated.
