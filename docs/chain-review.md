# Which half of the answer still has a source?

An editor has one notice about a repaired lift and another about a pending inspection. If the repair notice disappears, the inspection notice can still help. The editor needs to know which claim lost its source and which reference to check again.

Try this fictional example from the recorded search exercise. It runs offline with standard Python.

```sh
python tools/review_parts.py --example N31 --withdraw orchard04 --trace
```

The northbound repair loses its source. The southbound inspection still points to `orchard05`. That line needs a fresh review. The command changes no draft, clears no hold and says nothing about current service. The [Boston demo](https://saimanas2106.github.io/detour-loop/demo/#shift) uses its original recorded Pinecone and Sprite results. This experiment runs separately on local CPU scores.

For private CPU review, send a JSON object with `question` and `lines` to `python tools/review_parts.py --stdin --trace --models artifacts/semantic79`. Use neutral IDs as keys in `lines`. Add `--withdraw` followed by an existing ID to preview a removal when at least two lines are present. The command returns IDs and decisions without repeating the question or draft text.

- With a split, `trace.current` and `trace.after` show citations by part. `unresolved` lists parts with no proposed line. `retained` identifies references carried from the first view. `recheck` identifies parts whose original citation disappeared.
- With no split, `trace` is null. Compare `current.experimental_whole` with `current.standalone`. A suggested line still needs inspection. Experimental suggestions do not become selected lines.

## Six additional useful references

We took **70 published questions from eight new FAQ sites** and paired 44 of them into 22 two-question exercises. Each exercise started with two replies. We removed each reply in turn, giving 44 withdrawal presentations with 88 requested parts. Of these, 41 had a sufficient answer, 46 had a clear gap and one was uncertain.

| After removing one reply | Sufficient among suggested or visible | Answerable parts covered |
|---|---:|---:|
| Previous reader, fresh suggestions alone | 5/5 | 5/41 |
| Previous reader, including surviving references already visible in history | 23/24 (95.8%) | 23/41 (56.1%) |
| Experimental reader, including references marked for rechecking | **29/31 (93.5%)** | **29/41 (70.7%)** |

The previous interface already showed useful history. Giving that history full credit, the new reader recovered **six more sufficient references** without losing any of the 23. It also suggested one additional uncertain line. The first comparison was specified in the [plan](chain-plan.md). The history comparison is an additional check of what an editor could already find. No time savings were measured.

- With both replies present, the reader recognized 22 pairs instead of 19. Useful suggestions rose from 23/24 to 29/31. It covered both parts in 9 of 19 fully answerable exercises, up from 7. These and the post-withdrawal counts reuse the same material.
- After removal, 45 of 46 clear gaps stayed unresolved. This includes silence. It does **not** mean the reader explicitly asked for missing facts 45 times. Of 25 carried references, 23 were sufficient. The two errors came from carrying a request procedure that did not establish shuttle accessibility and advice that left a suitability question uncertain. Removing each site in turn yielded 92.6–96.3% precision and 67.6–74.3% recall.
- Six parts had an indirect answer with its line still available. Before removal, useful suggestions rose from 3 to 5. After removal, they rose from 1 to 5 compared with fresh scoring. This small, descriptive subset benefits from recognizing introductory clauses and preserving references.
- Three questions on the actual sites already split naturally. With all three passages present, four of six parts got sufficient suggestions. After removing the published answer, five clear gaps stayed unresolved and one uncertain reply was suggested. The [supplementary labels](../tools/chain_natural.py) were added during the main run before inspecting its results. They are separate from the locked primary test.

## Why this remains an experiment

For the primary comparison the reader sees one unchanged question with two passages at a time. First it sees the posted answer and a nearby rival. Then it sees two rivals without the posted answer. Each passage is judged separately. A rival can be sufficient and a posted answer can be inadequate. Uncertain suggestions count against precision. Silence earns no credit.

| Presentation | Suggestion precision | Suggestion recall | Correct requests among requests | Clear gaps explicitly flagged |
|---|---:|---:|---:|---:|
| Posted answer and rival | 42/47 | 42/67 | 1/10 | 1/2 |
| Two rivals | 3/12 | 3/5 | 34/35 | 34/62 |
| **Both two-passage presentations** | **45/59 (76.3%)** | **45/72 (62.5%)** | **35/45 (77.8%)** | **35/64 (54.7%)** |
| Separate three-passage check | 39/43 | 39/67 | 1/8 | 1/2 |

The additional agreement rule changed no whole-question decisions relative to the [earlier parts reader](../question_parts.py). Indirect recovery stayed at 4/6 in the paired test and 3/6 in the three-passage check. Neither the 95% target nor fewer unsupported suggestions was achieved. No correct suggestion or correct request was lost. Removing one site at a time yielded 73.6–78.0% paired precision and 59.6–66.7% recall.

**The hard case is a related reply that leaves the decision open.** Seven of 62 clear gaps with two rivals still received suggestions. A passage can say how to submit a request without saying whether the service exists. Conversely a booking step or a deadline can answer a question without a direct yes or no. The next comparison should distinguish those cases on new sources. The default editor remains unchanged. Use `--trace` only for manual inspection.

One more failure came from a fictional smoke test. A question about bringing a stroller was paired with a rule permitting folded pushchairs and an unrelated coat rule. The real local models requested evidence even with the pushchair rule present. The unit test with supplied scores checks how the agreement rule works when the scores align. It does not show that the underlying models recognize these synonyms. This example is outside the 70 questions.

## Reproduce the result

- The [reader and plan](https://github.com/SaiManas2106/detour-loop/commit/f35e8662270698816842efddf82894b73182b533) preceded sourcing. The [judgments, source hashes and evaluation code](https://github.com/SaiManas2106/detour-loop/commit/ef47dd3529f8a645affe1ce6d4e820e2c6e38eac) preceded primary inference. [Inspect the eight links and search log](../data/chain-sources.json) and [key](../data/chain-key.json). The sample includes shuttles, sightseeing boats and wildlife tours. It is not representative of all transit agencies or lift outages.
- The [exclusion check](../tools/chain_history.py) screened 173 prior domains, 2,486 normalized signatures and 1,832 earlier questions for phrase or near repeats. Unseen means new to this project evaluation. Pretraining exposure is unknown. Labels are project judgments. No independent panel or user study is implied.
- `python tools/chain_audit.py` checks the pinned records and recounts the results offline. `python tools/chain_eval.py --online` reconstructs the primary test from public pages with saved scores and checks both ID orders. Changed pages fail the fingerprint checks. With the original ignored local archives, `python tools/chain_audit.py --local artifacts` also repeats selection and both replays.
- To rerun local model inference with the [existing model files](coverage-review.md), use `python tools/chain_eval.py --local artifacts --models artifacts/semantic79` and `python tools/chain_natural.py --local artifacts --models artifacts/semantic79`. No live Pinecone calls, new cloud resources or uploaded drafts are needed.
