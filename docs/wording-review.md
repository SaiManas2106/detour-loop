# When an answer uses different words

A passenger asks about travelling without an adult. The draft discusses extra bags. In the previous booking review, that mismatch could go unflagged. The optional **coverage** check asks the editor for a passage that actually covers children. It cannot retract a previous warning, change a selection or certify a trip.

## Try it locally

```sh
python tools/try_response.py --example adult
python tools/try_response.py --example print
python tools/try_response.py --example arrival
python tools/try_response.py --example window
python tools/try_response.py --example sunday
```

The examples use the same [fictional passages and recorded CPU scores](../data/semantic-response-demo.json) for both readers. Compare the earlier warning with the **full experiment**. On the printing example the passenger can show a QR code on a phone. An on-board sale can resolve a reservation requirement, while leaving the booking window open. The Sunday case keeps the warning about a weekday sale. These illustrate intended behavior and are outside the evaluation.

- For the **released option**, run `python tools/citation_desk.py --coverage` on the local practice book. It includes the earlier booking check. For your own draft, provide [local JSON and installed models](semantic-review.md) to `python tools/review_question.py --stdin --models artifacts/semantic-models --coverage`. Supply a single selected ID and at least one other line. If you select multiple lines, their combined evidence receives the previous review.
- To inspect the experimental decisions without changing the editor, use `python tools/try_response.py --stdin --models artifacts/semantic-models` with the same JSON. This returns IDs, fixed messages and both warning decisions. No uploads, new models or cloud calls. The ordinary editor and `--booking` keep their previous behavior.

## The new test

[Plan and code before collection](https://github.com/SaiManas2106/detour-loop/commit/6ebb94f) · [Manifest, judgments and scorer before inference](https://github.com/SaiManas2106/detour-loop/commit/8a49714) · [Recorded decisions](../data/wording-scores.json)

The [earlier booking study](booking-review.md) improved only on questions with familiar wording. This time the [sampler](../tools/wording_panel.py) screened 1,838 prior normalized questions. Each of the 116 new questions has at least four words and shares **no four consecutive words** with another selected question or the 1,184 earlier examples available as text. No retraining or adjustment to frozen thresholds. A lexical screen cannot eliminate paraphrases or rule out exposure in model pretraining.

We selected 116 questions from 323 usable entries on 12 additional English-language passenger transport sites. See the [operator links, search order, exclusions and fingerprints](../data/wording-panel.json). Each question had its published answer and two other passages retrieved on the same page. [Project labels](../data/wording-key.json) cover all 348 selections. Six sufficient answers imply the requested decision. A separate label marks 73 questions with conditions. No independent human labels or time savings are claimed.

The main comparison uses the published reply versus its closest alternative, taking turns selecting each. One hundred pairs had one sufficient and one insufficient answer. Seven had neither, five had both and four involved an uncertain judgment. The latter 16 remain in the broader checks.

| Unfamiliar wording | Clear pairs | Useful prompts | False prompts | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| All | 100 | 56 → 57 | 12 → 12 | 82.4% → 82.6% | 56.0% → 57.0% |
| Manually marked conditions | 63 | 34 → 35 | 8 → 8 | 81.0% → 81.4% | 54.0% → 55.6% |
| Other questions | 37 | 22 → 22 | 4 → 4 | 84.6% → 84.6% | 59.5% → 59.5% |
| Keyword matches | 57 | 30 → 31 | 9 → 9 | 76.9% → 77.5% | 52.6% → 54.4% |
| Keyword controls | 43 | 26 → 26 | 3 → 3 | 86.7% → 86.7% | 60.5% → 60.5% |

Precision measures the useful share of warnings. Recall measures the share of insufficient selections caught. **95% precision was missed.** With 57 useful warnings, at most three false prompts would qualify. There are still 43 missed gaps. Omitting [ShuttleFare](https://www.shuttlefare.com/home/faq) removes the only primary gain. The editor caught a supplier pricing description offered for a luggage restriction. This is limited evidence of transfer.

When neither alternative answered the question, 46 of 208 unsupported selections triggered warnings, up from 42. With all three passages visible, 131 of 225 gaps triggered warnings, up from 128. False prompts stayed at 15 of 115 sufficient selections. Four distinct new catches across three sites include two answers unrelated to a pet question at [Okinawa Airport Shuttle](https://www.okinawa-shuttle.co.jp/en/faq/) and an unrelated answer to a dog policy question at [North Norfolk Railway](https://nnrailway.co.uk/faq/). These settings repeat passages. Do not add them together.

## Why only the additional warnings ship

The frozen reader marked eight other sufficient answers and one uncertain passage as possible evidence. It flagged none of the 225 insufficient passages as evidence. **It explicitly identified zero of six indirect answers.** The same one indirect answer triggered a false prompt in both versions. Five quiet cases do not count as recognition. For example, [Tri Delta Transit](https://www.trideltatransit.com/tri-myride-frequently-asked-questions/) supplies a phone option that implies an app is optional. The model still preferred another passage.

No existing warning was removed in the new sample. The additive check therefore produces the same warning results as the full experiment on these 812 selections. The option keeps every earlier warning by construction. The proposed removals and new evidence labels remain confined to the comparison. They have no demonstrated benefit here.

Earlier material informed development. On 919 clear historical pairs, the experimental reader increased useful warnings from 521 to 524 and reduced false prompts from 88 to 79. These are development results. No decision changed on 48 fictional pairs or 1,994 earlier practice selections.

## Reproduce

```sh
python tools/wording_audit.py
python tools/wording_eval.py
```

The first command recounts the records and checks practice behavior. The second prints site results, omissions, every changed decision and both conditional partitions. Each recorded triple of flags holds the original warning, a candidate evidence label and the candidate warning.

Add `--online` to the evaluation command to read the published passages at their recorded positions using their fingerprints. Changed content stops verification. Add `--models artifacts/semantic-models` to rerun inference with installed CPU models. Both versions use the same scores and both ID orders. The repository excludes original HTML and model files.

With matching archived sources in a local directory, `python tools/wording_eval.py --rebuild-history artifacts` reconstructs the historical files in that directory if absent. Then `python tools/wording_audit.py --local artifacts` checks history, selection, the two interfaces and development cases. Local sources for this round are `faq91-SITE.html` using the manifest site keys. The live replay verifies the selected passages. Full reconstruction of past sampling requires the historical snapshots.
