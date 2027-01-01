# Would this passage answer the question on its own?

An editor asks how to get a car onto a ferry without a reservation. The standby instructions disappear. The remaining paragraph tells **booked** drivers when to arrive. It still ranks first, but it no longer answers the question. On [Block Island Ferry](https://www.blockislandferry.com/faqs/) item 6 the experimental reader drops the suggestion and asks for confirmation.

**Decision — keep the new check optional.** In 103 simulated withdrawals with no answer left, it cut unsupported suggestions from 23 to 17. It kept every useful suggestion and correct request from the [compact reader](answer-gap-review.md) in all three settings. Two additional false requests on the original pairs lowered request precision. Neither primary precision measure reached our 95% target.

## Try it offline

```sh
python -B tools/read_alone.py --example bike
python -B tools/read_alone.py --example bike --omit-answer
python -B tools/single_search.py --example N49
```

The first example points to the bike reservation policy. The second keeps the departure and refund details visible and asks for confirmation. The third shows why the editor needs to see both lines of a compound answer. These are fictional examples with saved local scores.

## The same 108 real questions, twice

Each question first has its published reply and the most similar other FAQ reply. Then we simulate withdrawal by showing the two closest other replies. An alternative can still answer the question. These 216 presentations are dependent, with 105 answerable, 109 clear gaps and two uncertain cases. They form the primary comparison in the [frozen plan](single-plan.md).

| Measure | Compact | Previous four-model experiment | New check |
|---|---:|---:|---:|
| Suggested passage answers the question | 74/104 (71.2%) | 75/102 (73.5%) | **74/98 (75.5%)** |
| Answerable cases with a useful suggestion | 74/105 (70.5%) | 75/105 (71.4%) | **74/105 (70.5%)** |
| Requests that correspond to a real gap | 48/55 (87.3%) | 54/63 (85.7%) | 53/62 (85.5%) |
| Gaps that triggered a request | 48/109 (44.0%) | 54/109 (49.5%) | 53/109 (48.6%) |
| Previously useful suggestions lost | — | 1 | **0** |
| Previously correct requests lost | — | 6 | **0** |

Precision counts every suggestion, including unresolved ones. Only a sufficient passage earns credit. A request means asking the operator for evidence. It earns credit only when every passage is insufficient. Silence earns no credit. A bad suggestion can occur even when a different passage would work.

| Setting | Useful suggestions / all, compact → new | Useful / answerable, both | Correct requests / all, compact → new | Gaps found / all, compact → new |
|---|---:|---:|---:|---:|
| Published reply and one alternative | 71/77 → 71/77 | 71/101 | 3/10 → 3/12 | 3/6 → 3/6 |
| Two alternatives after withdrawal | 3/27 → 3/21 | 3/4 | 45/45 → 50/50 | 45/103 → 50/103 |
| All three, separate diagnostic | 65/71 → 65/71 | 65/102 | 3/9 → 3/10 | 3/6 → 3/6 |

After withdrawal, four of the six avoided suggestions became abstentions and two became requests. Three more gaps went from silence to requests. Of 103 clear gaps, 17 still got unsupported suggestions and 36 received neither a suggestion nor a request. The 50 correct requests alone would give a misleading picture.

- **Where the rule overreacts.** The new requests on the original pairs concern dog boarding near a railway ([Smoky Mountains](https://gsmr.com/faq/), item 6) and how to compare coach services ([FlixBus](https://www.flixbus.co.uk/tips-and-faqs), item 1). The project key accepts the published guidance in both. The earlier four-model experiment also missed an indirect answer about volunteer experience ([Bluegrass](https://www.bluegrassrailroad.com/faqs), item 9) after withdrawal. The new check retained it.
- **Unfamiliar wording.** Across both paired settings for 51 conditional questions, suggestion precision rose from 34/44 to 34/41 with recall unchanged at 34/49. Correct requests rose from 22/25 to 25/29 out of 52 gaps. Both compact and new found just 3 of 10 opportunities involving indirect answers.
- **Site sensitivity.** Removing each site in turn left four to six fewer unsupported withdrawal suggestions. New suggestion precision ranged from 74.2% to 77.8% and request precision from 83.9% to 87.3%. These are sensitivity checks, not confidence intervals.
- **Separate editor measure.** The earlier editor flagged 48 of 97 insufficient selections with 48 of 50 warnings correct. That task starts with a selected line. Its precision does not establish suggestion quality.

## What was frozen

[Rule and fit](https://github.com/SaiManas2106/detour-loop/commit/72ea9e3) preceded sourcing. [Source fingerprints, labels and evaluator](https://github.com/SaiManas2106/detour-loop/commit/b12c218) preceded scoring. During development an exploratory comparison paired two earlier batches of fourth-model scores in the wrong order. We corrected the ordering and repeated that comparison before choosing the rule. No new test scores entered training.

The [source ledger](../data/single-sources.json) includes skipped sites and the first 12 eligible sites. We screened English transport FAQs against 128 previous domains, 2,227 normalized questions and shared four-word sequences from 1,573 available questions. We also screened earlier selections and rejected word-set overlap of 75% or more. The sample uses unedited public questions and replies. The withdrawals and combinations are constructed. The [324 judgments](../data/single-key.json) are project labels, pending independent review. This guards against reuse within the project. It cannot establish that a pretrained model never saw a public page.

The [reader](../single_passage.py) scores each passage without seeing the alternatives, site identifier, rank or editor selection. An 18-coefficient regularized fit on 2,771 earlier judgments combines three model signals with wording and reply features. A fourth local model checks the complete passage. Both must give negative evidence at the [specified thresholds](single-plan.md) to mark it weak, with an exception for explicit replies to yes/no questions. The thresholds are not probabilities. Keep existing requests. If all passages are weak, ask for confirmation. Otherwise withhold a weak suggestion without promoting the runner-up.

| Status alone | Sufficient | Insufficient | Uncertain |
|---|---:|---:|---:|
| Corroborated | 17 | 1 | 0 |
| Unresolved | 78 | 122 | 1 |
| Weak | 10 | 94 | 1 |

Accepting only corroborated passages would retain just 17 of 105 sufficient passages. Even that small group contains an error. Ten sufficient passages were marked weak. We keep all text available for review.

## Why the Sprite keeps both citations

[Try the recorded handoff](https://saimanas2106.github.io/detour-loop/demo/#minute). At 10:15 choose **Pinecone + Sprite · Trace copies** and withdraw the entrance line. A poster and helpline need a new review. The Sprite preserved the citation links across a program restart. The other copies keep their state.

In a **separate replay** of the [60 earlier fictional questions](boston-shift.md), we checked both Pinecone meaning results for each question. Of 120 lines, the reader marked 37 weak, including 7 of 58 required lines, 9 of 22 extras and 21 of 40 from questions with no answer. Hiding every weak line would remove useful evidence.

For N49 the rider needs a step-free entrance and help with fares. The entrance sentence and fare desk sentence each look weak against the whole question. A supplementary check splits one explicit conjunction into two questions and displays evidence for each. The corresponding passage becomes unresolved for each part. The editor sees both original citations and a prompt to read them together. No fragment can approve the complete answer.

We added this diagnostic after the main test. It applied to 16 recorded questions and flagged possible partial support for three of the seven weak required lines. This exploratory result neither changes the frozen scores nor establishes a gain on new questions. The next test should include unseen multi-part questions, with individual facts withdrawn separately.

## Reproduce the comparison

```sh
python -B tools/fit_single.py
python -B tools/single_eval.py
python -B tools/single_audit.py
python -B tools/single_search.py
```

The offline commands check the saved fit, [decisions](../data/single-scores.json), changed cases, site sensitivity and recorded search evidence. No account is needed. With `python -B tools/single_eval.py --online`, source changes can stop reconstruction. Use `--local artifacts` instead with matching local captures and earlier archives. The local [audit](../tools/single_audit.py) additionally replays both ID orders, each passage in different combinations and 756 individual editor selections. All original reviews matched. Raw FAQ pages stay outside Git.

With the [four local models installed](answer-gap-review.md), add `--models artifacts/semantic-models` to the online or local evaluation or to the search replay to repeat CPU inference. For a [private draft](semantic-review.md) run `python -B tools/read_alone.py --stdin --models artifacts/semantic-models`. Use non-sensitive IDs. The JSON result keeps the original `review`, experimental `candidate` and per-line `whole` statuses separate. Follow `guidance` when it calls for reading multiple lines together. Incomplete comparisons fail closed. No result updates a draft, calls Pinecone or grants approval.
