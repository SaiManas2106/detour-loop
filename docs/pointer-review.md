# Can a reviewer find an answer written in different words?

[Try the warning comparison](wording-review.md) · [Frozen plan and rule](https://github.com/SaiManas2106/detour-loop/commit/5a98fe4) · [Judgments before inference](https://github.com/SaiManas2106/detour-loop/commit/f9618da) · [Decisions](../data/pointer-scores.json)

A passenger asks about boarding in Albany. A railway requires everyone to board at a particular station in New York City. The reviewer has to infer what that means for Albany. The passage can be useful even when it never repeats the destination in the question.

**The experiment is a reading aid.** It points to one passage to inspect. The editor keeps its own selection and every warning. It cannot certify a journey or resolve a conflict between sources. The warning study still measures **82.6% precision and 57% recall** on its own 100 clear pairs.

## See both a hit and a failure

```sh
python tools/try_pointer.py --example sunday
python tools/try_pointer.py --example print
```

These are fictional drafts with recorded scores. In the first example, inspect the weekend reservation rule before relying on a weekday sale. In the second, three models favor the printable receipt. That sentence says nothing about whether printing is compulsory. The line about showing the ticket on a phone is more useful. Keep the question open until the applicable terms are clear.

For private text use the same [local JSON format](semantic-review.md) with `python tools/try_pointer.py --stdin --models artifacts/semantic-models`. The installed model directory needs `qnli`, `mini` and the [pinned answer reader](../answerability.py) under `answer`. Use non-sensitive line IDs. Output contains the complete `--coverage` review, the suggestion ID if any, status and votes. It omits question and passage text. If only the answer reader fails, the review still runs. No cloud requests or saved choices.

## A new six-site test

The [source record](../data/pointer-sources.json) contains the search order, exclusions and text fingerprints. Of 101 usable entries on six English-language sites, 66 passed the wording screen. The fixed site quotas selected 50. None of the 50 shared four consecutive words with another selected question or the 1,300 earlier examples available as text. The sampler also excluded 1,954 prior normalized questions. No threshold or model changes followed collection. Similar paraphrases and prior exposure in model training remain possible.

We marked [150 passages](../data/pointer-key.json) before inference. Of those, 53 were sufficient to answer the question, 96 insufficient and one uncertain. Two answers required an inference. We tagged 35 questions with a condition. These are project judgments, without independent human review. Two different seasonal schedules can both be responsive when read separately, so a good score cannot establish the published facts.

The [pointer](../evidence_pointer.py) compares the first choices of the question inference model, passage relevance model and answer span reader. It checks vote agreement, strength and explicit conflicts. Models receive only the question and passages. Reversing the opaque IDs and order preserved the decisions.

| Same 50 questions | Suggestions | Sufficient | Precision | Questions with sufficient evidence located |
|---|---:|---:|---:|---:|
| Published answer plus two alternatives | 40 | 40 | 100% | 40/50 |
| Same setting, conditional questions only | 28 | 28 | 100% | 28/35 |
| Only the two alternatives | 14 | 3 | 21.4% | 3/3 |
| Alternatives only, conditional questions | 8 | 2 | 25% | 2/2 |

Precision counts sufficient suggestions divided by all suggestions, including uncertain ones. Coverage counts answerable questions where the reviewer was pointed to a sufficient passage. The settings reuse questions. Do not combine their counts. Ten abstentions with the original answer present count against coverage.

- The earlier [response check](../response_review.py) explicitly highlighted one sufficient passage in the three-passage setting. The new aid found that one too. Showing both would yield the same 40 suggestions. The response check highlighted no passage with the published answer withheld. This comparison concerns its additional evidence labels only.
- The pointer found **both** premarked indirect answers. [Toronto Harbour Tours](https://www.harbourtourstoronto.ca/about/faq) describes a continuous cruise and another way to reach the islands. [Hudson River Rail](https://www.hudsonriverrail.com/faq) specifies one boarding point. Two cases cannot establish general indirect-answer accuracy.
- With published answers withheld, three questions still had a sufficient alternative, one had an uncertain passage, and 46 had two insufficient passages. **The aid still suggested evidence for 11 of those 46.** Three wrong suggestions had unanimous votes. Six wrong suggestions came from 32 conditional questions with no sufficient alternative.
- The 95% target was met on the observed suggestions only when every question had an answer. Forty correct suggestions do not establish 95% reliability in future use. The missing-answer test rules out using this to clear warnings.

## Secondary check of the editor

After scoring the reading aid, we also replayed the **unchanged** booking and coverage checks on this same sample. This extra comparison was outside the pointer plan. It uses the original [frozen warning rule](../response_review.py) and the pre-inference judgments. Keep it separate from the [primary warning result](wording-review.md).

There were 49 clear pairs and one pair with two sufficient passages. The earlier booking check caught 27 of 49 gaps. Coverage caught 28 of 49. Both generated zero false warnings. Observed precision was therefore 100% in **both** versions, while recall rose from 55.1% to 57.1%. Twenty-one gaps went undetected. Neither indirect answer attracted a warning. A quiet review alone does not demonstrate understanding.

The only extra catch was at [Queensland Rail Travel](https://www.queenslandrailtravel.com.au/PolicyCentre/Pages/AccessibilityFAQ.aspx). A hearing loop description did not resolve a passenger's concern about sensory overload. The prompt was useful by the decision rubric, but the topic matcher mistook a quantity word for a parking reference. This gain cannot demonstrate correct reasoning. After scoring, we changed **the displayed explanation only** to avoid presenting a specific inferred topic unless its noun appears in the question. The warning still asks the editor to check applicability. The underlying word ambiguity remains. The [350 recorded decisions](../data/pointer-warnings.json) are unchanged, with the old and new prompt flags listed for each selected passage.

## What the extra models contribute

A post-study comparison forced each scorer to pick its top passage. With the published answer present, question inference found sufficient evidence on 33/50, relevance on **48/50**, and the answer reader on 45/50. Relevance alone found a sufficient passage on all 40 questions where the aid offered a suggestion. The aid avoided the relevance model's two errors at the cost of eight additional abstentions on answerable questions. Each individual scorer forced a choice on all 46 questions where neither alternative was sufficient.

A separate diagnostic revisited the six indirect answers from the [closed warning study](wording-review.md). The earlier response check marked none. The new aid located two, chose an insufficient passage once and abstained three times. These examples informed development. They are excluded from the fresh results.

**Decision** Keep the aid separate from the editor. The next useful test is whether a passage actually resolves the requested decision when the right answer is absent. Ranking related passages alone cannot settle that.

## Reproduce

```sh
python tools/pointer_audit.py
python tools/pointer_eval.py
```

The offline audit checks hashes, vote counts, the tables above and unchanged example reviews. The evaluation prints the full breakdown including overlap, uncertain passages and results with each site omitted. In each record the first list contains earlier explicit evidence positions, followed by the new position or null and the votes. Recorded positions are zero-based. The key uses one-based positions.

- Add `--online` to the evaluation command to verify the selected texts and repeat decisions using saved scores. Source drift stops verification. Add `--models artifacts/semantic-models` to rerun inference with installed CPU models.
- For full sampling reconstruction use `--local artifacts` with matching `faq92-SITE.html` files and the [earlier study archives](wording-review.md#reproduce). The site keys are in the source record. No original HTML or weights are bundled.
- To replay the secondary warning check add `--local artifacts` or `--online` to the audit command. Each mode reconstructs the six sites and uses the frozen scores.
- For the separate historical diagnostic, use `python tools/pointer_audit.py --historical artifacts --models artifacts/semantic-models` with the earlier pages and installed reader.
