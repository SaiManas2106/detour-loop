# Does this passage answer the question on its own?

An editor can get a different shortlist after a source disappears. A remaining line should not become more convincing just because its strongest competitor vanished.

The [new local verifier](../aligned_evidence.py) matches the meaning of individual words in the question to the passage. It uses both the average and weakest matches alongside sentence similarity, answerability, overlap, and signs of an explanation, condition or refusal. Each score is computed without the other candidates. The final decision still depends on which sources are available. An editor remains responsible for confirming a citation.

## How to inspect it

From a clean checkout, use Python 3.11 or newer. These examples use recorded fictional search results and local passage scores. They need no account, weights, network or live connector.

```sh
python -B tools/alignment_review.py --example W04.1 --withdraw forge07 --compare
python -B tools/alignment_review.py --example W13.2 --withdraw orchard07 --compare
python -B tools/fit_alignment.py
python -B tools/alignment_eval.py
python -B tools/alignment_audit.py
```

W04.1 asks about afternoon access. A morning escort rule is the wrong evidence. In W13.2, the word “those” depends on the preceding voucher question. The experimental check mistakenly withholds a valid express rule. Both examples come from a **separate historical regression test**. [The judge demo](https://saimanas2106.github.io/detour-loop/demo/#split) illustrates retrieval and an editor's scripted citations, not automatic acceptance by this model.

## What was held out

- [Fixed code, coefficients and criteria](https://github.com/SaiManas2106/detour-loop/commit/18f3133) before sampling. The [training fit](../tools/fit_alignment.py) uses 2,425 labeled historical pairs. The next 196 questions informed the design and thresholds. Neither group is part of the test below.
- [Fixed questions, source fingerprints and project labels](https://github.com/SaiManas2106/detour-loop/commit/bc13a29) before inference. The first six qualifying websites were [Bay Explorer](https://bayexplorer.co.nz/frequently-asked-questions/), [Cardiff Cruises](https://cardiffcruises.co.uk/help-faqs/), [Florida Bus Service](https://floridabusservice.com/faq/), [Rocky Rides](https://rockyrides.com/faq/), [Bus-service](https://bus-service.com/faq) and [Shuttle Park City](https://www.shuttleparkcity.com/frequently-asked-questions). The selector excluded 368 checked domains, screened similar question wording and found no exact match against 2,919 prior question and passage fingerprints. Public source pages can change.
- 53 English passenger questions, each with a posted response and two competing passages. Each of the 159 passage judgments concerns just one question and one answer. A passage can recur for different questions. Labels are project judgments without independent human review. Exposure during pretraining is unknown. This does not evaluate elevator outage detection.
- The main comparison uses the posted response with one competitor, then the two competitors alone. These 106 decisions are paired observations of 53 questions. A third removal and all three passages together provide additional controls. Reversing the input order is a consistency check. It never adds observations.
- Suggestions are correct only if the selected passage answers the question. Ambiguous choices count against precision. An operator request is correct only when every remaining passage is insufficient. Neither metric rewards a deferral.

## Prospective results

| Main comparison | Earlier reader | Alignment check |
| --- | ---: | ---: |
| Correct suggestions / suggestions | 42/52 | 42/52 |
| Answerable cases found | 42/61 | 42/61 |
| Correct operator requests / requests | 31/40 | 31/40 |
| Gaps explicitly identified | 31/43 | 31/43 |
| Unsupported suggestions on clear gaps | 6/43 | 6/43 |
| Valid indirect choices / opportunities | 6/19 | 6/19 |
| Deferred decisions | 14 | 14 |

**No improvement on this holdout.** The 95% project target was missed. Suggestion precision was 80.8%, recall 68.9%, and request precision 77.5%. There were 33/37 valid suggestions with the posted response present and 9/15 after removing it. All 212 decisions including controls were identical between readers. Leaving out each website in turn retained the tie. The new check stays experimental.

Why did it change nothing? A unique eligible alternative was required for recovery. In `cardiff.3` two passages described seasonal service, and both were sufficient. The reader deferred because it could not choose between them. In `bus.3` two passages established the same vehicle age. An existing operator request could never change, even for an implied answer such as `florida.8`. On the other side, in `bus.2` a normal baggage allowance scored well but never established whether extra luggage was allowed. A high score is not a guarantee of complete support.

A stronger test should distinguish “which line should an editor inspect first?” from “does any passage establish this fact?” The first can prioritize manual review even if the second remains unresolved. The original decision and its missing-evidence warning must remain visible.

## Earlier fictional station test

With the two original reading slots, each reader selected 24 correct passages from 24 suggestions, out of 35 answerable facts. The identical totals mask one recovered indirect answer (W10.2) and one lost indirect answer (W13.2). After each of the 35 required lines was withdrawn, unsupported replacements fell from four to one. The new check deferred W04.1, W09.1 and W17.1, but still missed the destination change in W15.2. These familiar questions do not establish precision on new sources.

## Additional verification

`python -B tools/alignment_eval.py --online` fetches the six public pages and verifies the recorded text fingerprints and decisions. A changed source stops replay. To repeat inference, add `--models PATH` with the pinned CPU weights and the [local reader](complete-review.md) running on loopback. The archived training matrix contains numerical features, without the passenger text.

For local review use `python -B tools/alignment_review.py --stdin --models PATH --compare` with JSON containing a `question` and `lines` mapping at least two IDs to current passages. Use non-identifying IDs. Output shows IDs, readings and scores without the private text. Scores are not probabilities. This tool cannot send a request, change citations or publish travel information.
