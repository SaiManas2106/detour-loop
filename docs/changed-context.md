# When a source disappears, should the next suggestion be trusted?

[Try the voucher example](https://saimanas2106.github.io/detour-loop/demo/#split). The express rule has been withdrawn. A local bus rule still ranks highly, but it doesn't establish the express fare. The editor keeps the citation for the voucher issuer and rechecks just the fare. This is a scripted, local replay of a recorded search. It does not publish passenger advice.

## Verify the editor handoff

Run `python -B tools/handoff_drill.py --example` for the voucher story. The editor retains `orchard07` for the issuer. The fare question reopens when `orchard09` disappears. When the rule returns, it still needs a fresh editorial decision. The [queue](../review_handoff.py) reads all pending questions in one transaction. It shows the full question, the missing lines and any unaffected citations. It excludes rankings and unconfirmed evidence.

Run `python -B tools/handoff_drill.py` for all 20 recorded two-part questions. The drill uses three separate temporary books. Each time it scripts a selection at the same rank for all 40 parts, then withdraws each distinct selected source and reopens the local database with no connector. It repeats each event, attempts a stale save, restores the line, reopens the database again and explicitly confirms each affected citation.

| Local checks across the three books | Count |
| --- | ---: |
| Withdrawal events / events affecting more than one fact | 105 / 15 |
| Reopened facts with no automatic substitute | 120 / 120 |
| Unaffected companion citations retained in these questions | 108 / 108 |
| Stale saves rejected | 120 / 120 |

These are repeated software checks using archived rankings. The script deliberately selects lower-ranked lines too. It tests recovery regardless of whether a chosen passage is correct. It measures neither human time savings nor live Sprite uptime. [The earlier private run](witness-review.md) tested retrieval and saved rankings across a program restart. This new drill ran locally.

[Compare the review policies](https://saimanas2106.github.io/detour-loop/demo/#split) after selecting **Split the question** and **Withdraw express rule**. The baseline counts both facts in each affected question once per event, even when both depend on the missing source. The targeted queue counts only the affected citations.

| Scripted citation choice | Withdrawals | Reopen both parts | Only affected facts | Kept |
| --- | ---: | ---: | ---: | ---: |
| First result | 38 | 78 | 40 | 38 |
| Second result | 32 | 72 | 40 | 32 |
| Third result | 35 | 78 | 40 | 38 |
| All three runs | 105 | 228 | 120 | 108 |

The [demo builder](../tools/split_demo.py) counts affected questions directly from the scripts and compares the totals with the actual review queue after each withdrawal. Rechecking just the affected citations reduced the number of facts returned to the queue by 108/228, or 47% rounded. A fact is not a unit of staff time. Each job still shows the whole passenger question for context.

## Inspect a replacement offline

Use Python 3.11 or newer from a clean checkout. No credentials, models or network are needed for these recorded examples.

```sh
python -B tools/review_replacement.py --example W04.1 --withdraw forge07 --compare
python -B tools/review_replacement.py --example W09.1 --withdraw canal04 --compare
python -B tools/review_replacement.py --example W17.1 --withdraw summit01 --compare
python -B tools/review_replacement.py --example W15.2 --withdraw pier11 --compare
```

The first passenger asks about 2 pm. The surviving rule ends at noon. The second asks to enter, but the next line describes an exit. The third needs the upper doors and gets directions downhill. All three are deferred by the narrower experiment. In the fourth, a bus at the same location serves a different destination. The reader had no prior selection, so the narrow check warns about the missing context but leaves the proposal unchanged. These are **development examples** from the [recorded Pinecone search](witness-review.md). All 120 single withdrawals across 40 question parts were replayed locally.

For a local draft, use `--stdin --withdraw ID --models PATH` in place of `--example` with the [local reader setup](complete-review.md). Supply JSON with `question` and `lines` mapping at least three IDs to text, including the line to withdraw. The report shows only IDs, decisions and reasons for private inputs. The optional `--compare` shows the research decision. The tool neither writes citations nor sends a request. Unpublished material should stay out of public demos.

## Two precommitted tests

For each question, start with the posted response and two competing passages. Test every single withdrawal in both orders. The primary comparison includes two presentations per question, the posted reply with its first competitor and the two competitors alone. These presentations share a question. Reversing order is an invariance check and never increases the sample size.

A suggestion succeeds only if that passage by itself answers the question. An unsupported suggestion on a clear gap means neither remaining passage answers. A suggestion on an ambiguous case or the wrong passage when a good alternative exists also counts against precision. An operator request succeeds only on a clear gap. Deferring a decision counts as neither a successful suggestion nor a correct request.

### First test, six sites

The [broad check](context-plan.md) was frozen at `149b3bc` and [56 questions with 168 passage judgments](../data/context-key.json) at `2e087e1`. The primary comparison covers two withdrawals per question.

| 112 presentations | Valid suggestions | Recall | Correct requests | Unsupported on gaps | Indirect recognized |
| --- | ---: | ---: | ---: | ---: | ---: |
| Earlier reader | 39/59 | 39/57 | 27/33 | 12/48 | 7/13 |
| Broad check | 38/54 | 38/57 | 28/35 | 9/48 | 7/13 |

This failed the recall requirement. Across all three withdrawals, two correct answers were lost, `golden.3` and `wanaka.3`. Neither had a prior selection. Removing an unused line could therefore wrongly disqualify an answer. We retired the broad override.

### Second test, four additional sites

The [follow-up](selected-context-plan.md) was frozen at `febb779`. The [33 questions with 99 passage judgments](../data/selected-context-key.json) were committed at `bbfaf74` before local inference. The new check only defers a suggestion if the withdrawn line was previously selected. It can never create a new operator request.

| 66 presentations | Valid suggestions | Recall | Correct requests | Unsupported on gaps | Indirect recognized |
| --- | ---: | ---: | ---: | ---: | ---: |
| Earlier reader | 22/28 | 22/38 | 18/25 | 6/27 | 5/18 |
| Narrow check | 21/27 | 21/38 | 18/25 | 6/27 | 4/18 |

**The 95% goal was missed. Neither override ships as the default.** The one changed decision was `bigbus.7`. A description of what a rental includes established insurance indirectly. Penalizing the missing subject suppressed that valid answer. Omitting that website leaves the two readers tied. Omitting any other website leaves one lost answer. Across all three withdrawals the earlier reader found 42/68 valid answers versus 41/68. Restricting to the 18 removals of an earlier selection gives 3/6 versus 2/5 valid suggestions and 3/4 versus 2/4 recall.

Of the six unsupported suggestions on clear gaps in the main comparison, three repeated an earlier selection, one followed no earlier selection, and two replaced a withdrawn choice. A guard restricted to replacements could only affect two. The next experiment should test whether the original passage covers **every requested detail**, independently of the rank and the other candidates. Evaluate implied support as well as incomplete replies on another precommitted set. Keep both of these panels for development only.

## Reproduce the results

```sh
python -B tools/context_guard_audit.py
python -B tools/context_guard_eval.py
python -B tools/selected_eval.py
```

The first command verifies the saved records, the failure breakdown, the rejected release decisions and the handoff drill. The other two give counts, changed cases and sensitivity to leaving out each website. Add `--online` to either evaluation to fetch the original public pages, verify fingerprints and replay the recorded model outputs. Changed text stops the replay. Full inference additionally needs the existing local weights and loopback model described in the [reader notes](complete-review.md).

The [first source list](../data/context-sources.json) excludes 341 previously checked domains. The [second](../data/selected-context-sources.json) excludes 356. New sites, questions and passages were screened against project history. These are English passenger FAQs with project judgments, not independent human labels, new live Pinecone searches or elevator outage notices. Prior exposure during model pretraining is unknown. The two sets tested different rules and must stay separate.
