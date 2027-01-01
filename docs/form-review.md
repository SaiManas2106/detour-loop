# Can the reader tell whether the passage actually answers the question?

A traveler asks about bringing a stroller. A draft permits folded pushchairs. The earlier reader asked for more evidence. The new comparison points to the restriction. Remove the restriction and the suggestion disappears. This is a **fictional regression check**. It shows the intended behavior on a known problem.

On a separate test of **82 new passenger questions from 10 websites**, the reader made two fewer unsupported suggestions and kept every correct decision. Both changes concerned restrooms. Neither equivalent wording nor indirect answers improved on the real sample. The experimental reader remains optional.

## Test on published questions

Each question appeared twice in the primary test. In the first presentation, the editor had the posted reply and a related alternative. In the second, the posted reply was removed and two alternatives remained. A rival can be sufficient and the posted answer can be inadequate. The 164 presentations are dependent. The separate three-line check does not enter the primary score.

| Setting | Earlier suggestion precision | New suggestion precision | Recall, both | Suggestions on clear gaps, earlier → new |
|---|---:|---:|---:|---:|
| Posted answer and rival | 63/71 | 63/71 | 63/78 | 3 → 3 of 4 |
| Two rivals only | 3/22 | 3/20 | 3/4 | 18 → 16 of 75 |
| **Both two-line presentations** | **66/93 (71.0%)** | **66/91 (72.5%)** | **66/82 (80.5%)** | **21 → 19 of 79** |
| Separate three-line check | 59/65 | 59/65 | 59/78 | 3 → 3 of 4 |

The two gains were abstentions, not new warnings. On [Starr](https://www.starrtours.com/frequently-asked-questions/) and [Vermont Translines](https://vttranslines.com/faqs/), itinerary or reservation text stopped winning a restroom question when the real answer was absent. The reader explicitly asked for evidence on 36 of 79 clear gaps. Of 43 requests, 36 were correct (83.7%). With one site removed at a time, paired suggestion precision ranged from 70.7% to 73.4% and recall from 80.0% to 81.3%.

- On tagged indirect answers, both readers found 10 of 14 opportunities. On equivalent expressions, both found 13 of 24. A tagged passage can appear in more than one setting. The two subsets can overlap.
- The [review key](../data/form-key.json) labels sufficiency. It cannot certify facts. For example, two Starr passages give different itinerary deadlines. Each supplies a deadline, so each earns credit for addressing the question in isolation. An editor must resolve the conflict before relying on either.
- Of 91 suggestions, 23 were insufficient and two uncertain. The earlier `supported_vote` decision accounted for 15 of these 25 errors. Only six came from a relative lead. Even removing every relative-lead error would leave 66/85 (77.6%). If useful hits stay at 66, reaching 95% would require avoiding at least **22 of the 25 errors** without losing a hit. This calculation describes the gap, not a result.
- Strong topical scores still confuse restrictions with permission and contact instructions with confirmed service. One example pairs a question about luggage storage location with a baggage allowance. The next test should verify the requested relationship and the supporting clause together. Do not select thresholds on this sample.

## Inspect the check locally

The [new comparison](../answer_form.py) uses the existing five local model signals, checks for a missing fact and can flag a single relevant policy clause despite different wording. It keeps both the source and the editor’s selections intact. It never uses the operator, answer key or passage position to decide.

```sh
python tools/form_audit.py
python tools/form_practice.py
python tools/review_parts.py --example N31 --withdraw orchard04 --compare-form
```

The first command verifies the recorded public and practice results offline. The second runs the [controlled wording comparison](../tools/form_practice.py) from saved scores. The third compares earlier and candidate decisions on a fictional two-part lift question. No cloud requests or saved changes are needed.

With [the local CPU models](coverage-review.md), pipe a JSON object with `question` and `lines` to `python tools/review_parts.py --stdin --models artifacts/semantic79 --compare-form`. Use neutral IDs as keys in `lines`. Inspect `current.form.whole` for the separate earlier and candidate suggestions and `current.form.parts` for per-part output. Add `--withdraw` with an existing ID to see `after.form`. These outputs are for review only. The comparison does not populate the active citation list or change the prior [withdrawal trace](chain-review.md).

## Controlled wording check

Ten fictional pairs use two wordings each. Each wording is also tested without its answer. The first pair repeats a known failure. The cases were written after the rule was frozen and deliberately exercise terms it covers. They are separate from the published questions.

| Measure | Earlier | Candidate |
|---|---:|---:|
| Correct citations when the answer was present | 10/20 | 16/20 |
| Pairs correct in both wordings | 3/10 | 7/10 |
| Suggestions after removal | 3/20 | 3/20 |

The reader still missed the word “lift” in a service-status question it handled with “elevator”. It also confused amenities at a terminal with amenities on board. The available evidence does not justify a general synonym or 95% claim.

## Reproducibility

The [rule and plan](https://github.com/SaiManas2106/detour-loop/commit/cccb868c80ec92cde897d7a52464ccf1f3299ada) preceded the search. The [fingerprints, judgments and scorer](https://github.com/SaiManas2106/detour-loop/commit/0605861c30c40a63ab8fa161408aef886e4ac95c) preceded inference. See the [source links and exclusions](../data/form-sources.json) and [sampling plan](form-plan.md). Earlier questions informed development. The public sample was new to this evaluation, with no assurance about pretraining exposure. Labels are project judgments. The sample covers passenger FAQs, not live outage operations or independently measured staff time.

`python tools/form_eval.py --online` reconstructs the ten sources, verifies their hashes and checks both ID orders with saved scores. Changed pages fail the check. With the original local snapshots, `python tools/form_audit.py --local artifacts` replays the sample selection and both comparisons. For model inference, run `python tools/form_eval.py --local artifacts --models artifacts/semantic79` and `python tools/form_practice.py --models artifacts/semantic79`.
