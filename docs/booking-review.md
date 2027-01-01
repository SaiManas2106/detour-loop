# When a passenger can buy on board

**A reservation requirement and a sales window are different facts.** In this fictional example, the driver sells tickets when seats are available. An editor can use that line to explain whether the rider needs a reservation. The same line leaves the earliest booking date unanswered.

Run from the repository root with Python and the recorded scores. No packages, accounts or network are needed for these examples.

```sh
python tools/review_question.py --example need
python tools/review_question.py --example limit
python tools/review_question.py --example open
```

1. **Need a reservation?** The driver line stays selected. The optional booking check keeps the timing line visible as context and retires the separate advance notice prompt.
2. **How far ahead?** Keep the driver line selected. The check now points to the timing line as evidence for the booking window.
3. **Choose the timing line.** The 30-day window addresses this request. A person still checks the conditions and makes the decision.

For the saved practice desk, run `python tools/citation_desk.py --booking`. For private drafts use [the local CPU setup and JSON format](semantic-review.md) with `python tools/review_question.py --stdin --models artifacts/semantic-models --booking`. Include one line ID in `selected` to check its booking evidence against alternatives. The option includes the requested-fact and trip-condition checks. The default editor is unchanged. The experimental fare comparison and booking option run separately. No citation is selected, removed or approved by these checks.

## Where the change helped

In the [first study](booking-plan.md), a useful prompt flags a selected passage that leaves the question unanswered. A false prompt questions a sufficient passage. Precision is the useful share of prompts. Recall is the share of insufficient selections caught. Each clear pair has one sufficient and one insufficient answer. Evaluate selecting each in turn. No warning does **not** mean the passage is correct.

| First study | Clear pairs | Excluded | Useful, before → after | False, before → after | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| All | 105 | 33 | 63 → 63 | 22 → 18 | 74.1% → 77.8% | 60.0% → 60.0% |
| Booking by topic | 67 | 24 | 42 → 42 | 18 → 14 | 70.0% → 75.0% | 62.7% → 62.7% |
| Booking by keyword | 68 | 22 | 42 → 42 | 20 → 16 | 67.7% → 72.4% | 61.8% → 61.8% |
| Other keywords | 37 | 11 | 21 → 21 | 2 → 2 | 91.3% → 91.3% | 56.8% → 56.8% |

Three corrections concerned recommended booking times, on [Canyon Transportation](https://canyontransport.com/faq/), [City Cab](https://citycabpr.com/frequently-asked-questions/) and [Matsuba Taxi](https://matsuba-taxi.com/en/faq.html). One was a purchase procedure on [Via Ferry](https://viaferry.com/faq/). The gain survives omitting any one site. Three similar fixes still give limited evidence about different kinds of requests.

Across all 138 questions with three passages visible, 155 of 254 insufficient selections were caught and false prompts fell from 43 to 39 of 156 sufficient selections. Four selections were uncertain. When **both alternatives were insufficient**, the editor preserved all 73 previous warnings among 218 proposals. A shortcut using relative model scores alone lost one of those warnings. These settings reuse the same passages. Never add their counts together.

**95% remains unproven.** With 63 useful warnings, precision of at least 95% permits at most three false prompts. There were 18 and 42 gaps went undetected. The benefit measured here is four fewer interruptions on the main comparison. There is no measured staff time or cost saving.

## Did indirect answers improve?

The first study marked 22 sufficient answers in advance where an instruction, consequence or alternate transaction implies the answer. With all passages visible, 11 triggered false prompts before and after the change. Nine of those prompts recommended comparing another passage.

A [separate experiment](implication-plan.md) tested whether such instructions could justify keeping the selection without raising a comparison. We used the first booking rule as the baseline. The new pattern matched five of 80 other sufficient selections, **zero of 12 indirect answers**, zero of 141 insufficient selections and zero of four uncertain ones. It changed no decision. Four indirect answers still triggered prompts, all for apparently missing details. **This extension stays outside the editor.**

| Second study | Clear pairs | Excluded | Useful | False | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| All, both methods | 55 | 24 | 28 | 8 | 77.8% | 50.9% |
| Booking by topic | 30 | 18 | 16 | 6 | 72.7% | 53.3% |
| Booking by keyword | 30 | 17 | 16 | 6 | 72.7% | 53.3% |
| Other keywords | 25 | 7 | 12 | 2 | 85.7% | 48.0% |

At 28 useful warnings, at most one false prompt would permit 95%. When all three lines were visible, 76 of 141 insufficient selections were caught and 21 of 92 sufficient passages drew prompts. When both alternatives were insufficient, 37 of 122 selections drew warnings. Recall stayed constant **within** each comparison. The samples differ in difficulty.

**Exploratory checks after scoring.** Applying the first rule to the second sample against the older detail reader prevented one false prompt outside the primary pairs. There was no gain on the 55 clear pairs. Silencing all prompts whenever both CPU scores were nonnegative would have removed four false prompts on each sample, but also one useful warning on the first. Keep the warning. Fourteen of 18 remaining primary false prompts on the first study and seven of eight on the second involved missing detail cues. Future work should test whether the same service, time and booking condition follow from the selected passage even when the answer uses different words. Test on a new sample before changing decisions.

## New sites can still use familiar wording

**All four primary corrections shared at least one four-word sequence with an earlier question.** New URLs and different complete questions were insufficient to show an improvement on unfamiliar phrasing.

After scoring, we split the frozen decisions by exact wording overlap. For each question, take every run of four consecutive words, ignoring case and punctuation. Check against 919 earlier public examples, 48 practice questions and all other questions in the same sample. For the second sample also include the first 138 questions as history. Set aside both sides of any repeat within a sample. The [overlap record](../data/booking-overlap.json) marks earlier matches E, within-sample matches only C, no match N and short questions S. S is reported separately within the remaining group.

| Exploratory split | Clear pairs | Useful | False, before → after | Precision, before → after | Recall, unchanged |
|---|---:|---:|---:|---:|---:|
| First, shared phrasing | 66 | 39 | 15 → 11 | 72.2% → 78.0% | 59.1% |
| First, remaining | 39 | 24 | 7 → 7 | 77.4% → 77.4% | 61.5% |
| Second, shared phrasing | 33 | 15 | 8 → 8 | 65.2% → 65.2% | 45.5% |
| Second, remaining | 22 | 13 | 0 → 0 | 100% → 100% | 59.1% |

This is a sensitivity check, added after the main comparisons. Common openings can match unrelated requests and paraphrases can evade it. The last row has just 13 warnings and no gain over its reference. It cannot establish 95% precision. The main denominators, rules and release decisions are unchanged.

## How to verify

We froze each rule and plan before finding its sources, then committed the page manifests, project labels and scoring code before inference. No model weights, search results or cutoffs were fitted to either set. The first sample became development material for the second. Both are now historical evidence.

| Step | Booking check | Indirect experiment |
|---|---|---|
| Rule and plan | [cf322a8](https://github.com/SaiManas2106/detour-loop/commit/cf322a8) | [d763678](https://github.com/SaiManas2106/detour-loop/commit/d763678) |
| Pre-scoring record | [6330a68](https://github.com/SaiManas2106/detour-loop/commit/6330a68) | [536b742](https://github.com/SaiManas2106/detour-loop/commit/536b742) |
| Sites and eligible entries | [12 sites, 395 entries](../data/booking-panel.json) | [8 sites, 208 entries](../data/implication-panel.json) |
| Selected questions and labels | [138 questions, 414 judgments](../data/booking-key.json) | [79 questions, 237 judgments](../data/implication-key.json) |
| Scores and decisions | [Booking outcomes](../data/booking-scores.json) | [Indirect outcomes](../data/implication-scores.json) |

These are real published English-language passenger transport and ticketing FAQs, including tourist services. They are new to these project evaluations. The [sampler](../tools/booking_panel.py) checked for repeated normalized questions against 1,621 prior entries in the first study and 1,759 in the second. Similar meanings can recur and model pretraining exposure is unknown. The sites are a targeted sample. The labels are project judgments without independent human review. No rider conversations, live search traffic or measured staff time enter the counts.

Each question has its own published answer plus two different answers retrieved on that page by BM25. Each selection is judged separately. The primary comparison uses the original and the nearest alternative. The first sample excluded 20 pairs where both were sufficient, nine where neither was sufficient and four uncertain pairs. The second excluded 14, six and four respectively. Both possible ID orders have to give the same decisions. Repeated settings measure sensitivity.

```sh
python tools/booking_audit.py
python tools/booking_eval.py
python tools/implication_eval.py
```

The first command checks the pinned records, counts, release decisions and 1,994 practice selections. The next two show individual sites, omissions and changes. Each selection has three flags. The outside flags record the baseline and proposed prompt. The middle flag is the score-only comparison in the first study and a text pattern match in the second.

To replay from public pages, add `--online` to either evaluation command. Add `--models artifacts/semantic-models` for fresh CPU scoring with the two installed models. A change to the sampled content stops replay. The repository stores positions, fingerprints, judgments and numeric output. Third-party pages stay with their publishers. With matching local copies named `faq89-SITE.html` and `faq90-SITE.html` using the manifest site keys, run `python tools/booking_audit.py --local artifacts` to compare the editor, prompt reasons and exploratory transfer.

Prior materials are regression tests. On 759 clear earlier pairs, the first check kept 430 useful warnings and reduced false prompts from 73 to 62. The second rule on 864 earlier pairs, including the first study, kept 493 useful warnings and reduced false prompts from 80 to 78. Both left 48 fictional pairs unchanged. With all earlier source files available, use `python tools/booking_audit.py --local artifacts --development artifacts` to reconstruct the overlap groups and development scores. Neither development score estimates future performance.
