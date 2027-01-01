# Can a passage stand on its own?

Freeze the [rule](../single_passage.py), [training features](../data/single-fit.json) and plan before sourcing another question. Keep the editor, previous models, saved selections and recorded cloud results unchanged. No paid inference.

## What changes

- Fit 18 regularized logistic coefficients on the 2,771 earlier clear judgments used by the [previous fit](../tools/fit_passages.py). Add general features for question form, short replies, word and phrase overlap and agreement between the existing three scores. No operator, position, instance ID or answer key enters the feature vector. The tendency for lexical retrieval to pick misleading alternatives can influence this fit.
- Read one complete passage at a time with the [existing fourth model](../passage_judge.py) and the [new fit](../tools/fit_single.py). Mark weak if support is negative and the fourth margin is at most −ln(9), except explicit replies to yes/no questions. Mark corroborated if support is at least ln(3) and the fourth margin at least ln(9). Otherwise leave unresolved. These are comparison thresholds, not calibrated probabilities.
- Start with the [compact control](answer-gap-review.md). Retain prior requests, ask if all passages are weak, and withhold a weak suggestion without suggesting a runner-up. Count every suggestion retained, even unresolved ones. Test the prior four-model experiment alongside both methods. No change to public guidance.
- Earlier studies are development only. On 201 earlier questions we explored softer cutoffs, removing the explicit reply exception and adding new suggestions. The chosen rule removed six of 52 unsupported suggestions in simulated gaps and preserved all previous useful suggestions on that subset. No tuning on new data.

## One prospective test

Use the [previous sampling procedure](answer-gap-plan.md) on the first 12 eligible new English transport or ticketing FAQ sites. Exclude 128 domains, 2,227 normalized questions and shared four-word sequences against 1,573 available questions and earlier selections. Drop word set overlaps of 75% or more without topping up. Record skipped sites. Use the actual published reply and the two closest other FAQ answers. Commit fingerprints, site order, project judgments using the [same rubric](booking-plan.md) and scoring program before inference. No question rewrites. No replacements after inference. Check both ID orders. A failed scorer is an error.

Score each passage alone, then the reply and closest rival, the two rivals after withdrawal, and all three together. Report every setting separately. The primary precision and recall comparison pools the two two-passage presentations as before. Count uncertain suggestions as errors, count only requests on all-insufficient presentations as correct, and give no credit for silence. Check conditional questions and site sensitivity. Report lost useful suggestions individually. The settings are dependent.

Success requires strictly fewer unsupported suggestions among all-insufficient withdrawals, no loss of any earlier useful suggestion or correct request in any setting, and at least 95% precision for both suggestions and requests on the pooled comparison before rounding. Undefined precision fails. Keep the feature experimental pending independent review even if the targets pass. No retraining on this test.
