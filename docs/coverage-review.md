# One rider, two questions

A passenger wants to enter without stairs and ask about a ticket price. The entrance notice changes. Which advice should an editor revisit?

[Try the Boston replay](https://saimanas2106.github.io/detour-loop/demo/#minute). At 10:15 choose **Pinecone + Sprite · Trace copies**. Withdraw the entrance line, restore it, reset, then withdraw the fare desk line. The first withdrawal reopens two copies. The second reopens none. Pinecone retrieved both sentences and a Fly.io Sprite preserved the specific citations across a program restart. The two recorded outcomes come from the [prior retrieval exercise](boston-shift.md). Local reading experiments below do not change the recorded outcomes or the editor.

## What changes when each part has its own citation?

On 30 constructed two-part requests, separate reading found **40 of 56 answerable parts**, up from 15 with a single suggested passage. It covered both parts in **16 of 26** fully answerable requests. A system limited to recommending one passage cannot cover two answers on different lines. This comparison measures that design choice as well as reading quality.

| With both replies present | Correct / suggested | Correct / answerable | Fully covered |
|---|---:|---:|---:|
| Earlier reader, whole question | 15/32 | 15/56 | 0/26 |
| New reader, whole question | 16/34 | 16/56 | 0/26 |
| New reader, separate parts | **40/42 (95.2%)** | **40/56 (71.4%)** | **16/26** |

The 95.2% is specific to this constructed setting. There were 60 requested parts, 56 answerable, two clear gaps and two uncertain. Each whole-question suggestion is checked against both requested facts, so one correct fact does not earn credit for the other. The split reader gained 28 useful part citations and lost three. It detected 27 of 30 pairs. The three missed splits stayed in the denominator and account for the three lost citations. One started as an imperative and two included an introductory clause.

**Withdrawals exposed the cost of caution.** We removed each answer separately in 60 further presentations. With just one line left, the split reader cited 8 of 57 answerable parts. All eight were sufficient. It left all 61 clear gaps unresolved. The earlier whole reader suggested nothing. The new whole reader made two part suggestions with one correct. The interface preserves earlier surviving references as context for a human, separate from fresh model output.

The cases pair adjacent, unedited questions from the same operator. They are a controlled stress test, not 30 naturally occurring conversations. Two original questions in the real sample also split. For [Lake Express](https://www.lake-express.com/plan-your-trip/travel-faqs/) the same passage supported vehicle dimensions and trailers. For [Granite State Railway](https://gsscenic.com/frequently-asked-questions/) the system suggested a source for opening times but left the location unresolved. Two examples cannot establish generalization.

## First prospective test on 91 real questions

We froze the [rule and plan](https://github.com/SaiManas2106/detour-loop/commit/ebe4acc) before searching, then [sealed the sources, key and scoring code](https://github.com/SaiManas2106/detour-loop/commit/d0afaba) before model inference. The first ten qualifying sites contributed 91 questions from a pool of 244 entries. Three passages each gave 273 judgments, with 90 sufficient, 177 insufficient and six uncertain. [Source ledger](../data/coverage-sources.json) · [Project judgments](../data/coverage-key.json) · [Numeric record](../data/coverage-scores.json)

| Setting | Suggestion precision, earlier → new | Suggestion recall, earlier → new | Correct requests / all, both |
|---|---:|---:|---:|
| Published reply and one alternative | 58/62 → 57/60 | 58/85 → 57/85 | 1/7 |
| Two alternatives after withdrawal | 3/19 → 3/18 | 3/5 → 3/5 | 33/33 |
| **Both paired settings** | **61/81 (75.3%) → 60/78 (76.9%)** | **61/90 (67.8%) → 60/90 (66.7%)** | **34/40 (85.0%)** |
| All three, separately | 55/59 → 54/57 | 55/85 → 54/85 | 1/6 |

The [standalone reader](single-review.md) and the first candidate each found 5 of 12 indirect-answer opportunities and requested confirmation for 34 of 86 clear gaps. Unsupported suggestions after withdrawal fell from 15 to 14 out of 83 clear gaps. Removing one site at a time put the new paired suggestion precision at 73.9–79.4% and recall at 64.6–70.5%.

**Why the first candidate stayed experimental.** Its extra topic check suppressed a valid coupon restriction on [Seminole Gulf Railway](https://semgulf.com/faq/), item 1, in the original pair and the three-passage setting. Three older model signals favored it. Low topic similarity and a negative fourth score overruled them. The same check removed an irrelevant answer about group rates for a seating question and an uncertain one-word answer on another site. None of the hoped-for new indirect suggestions transferred. Even the original-pair result of exactly 95% cost a useful answer.

## Second prospective test on 60 other questions

We [froze an additive rule](https://github.com/SaiManas2106/detour-loop/commit/89dfe5c) that keeps every earlier standalone suggestion and request. It can fill an abstention when a policy or instruction has enough independent support. The [six new sites and judgments](https://github.com/SaiManas2106/detour-loop/commit/73fa982) were locked before running the models. This time 60 questions from 201 entries gave 180 judgments, with 63 sufficient, 113 insufficient and four uncertain. [Source ledger](../data/policy-sources.json) · [Project judgments](../data/policy-key.json) · [Numeric record](../data/policy-scores.json)

| Setting | Suggestion precision, earlier → additive | Recall, both | Correct requests / all, both |
|---|---:|---:|---:|
| Published reply and one alternative | 38/43 → 38/45 | 38/54 | 0/1 |
| Two alternatives after withdrawal | 3/18 → 3/19 | 3/7 | 18/19 |
| **Both paired settings** | **41/61 (67.2%) → 41/64 (64.1%)** | **41/61 (67.2%)** | **18/20 (90.0%)** |
| All three, separately | 34/38 → 34/39 | 34/54 | 0/1 |

Both found 2 of 6 indirect opportunities and requested confirmation for 18 of 55 gaps in the paired comparison. There were no lost earlier hits. The three extra suggestions included an advertising paragraph for a feedback question, a transfer rule for a fare-cap question and a passage on discounted fares with conflicting terms. [Guelph](https://guelph.ca/living/getting-around/bus/faqs/) · [Regina](https://www.regina.ca/transportation-roads-parking/transit/coming-soon-new-transit-fare-system) · [Irish Ferries](https://www.irishferries.com/uk-en/frequently-asked-questions/ireland-uk-routes/)

With one site removed at a time, additive suggestion precision ranged from 59.3% to 69.4%. Rerunning the first candidate here also lost a useful answer and gave 40/61 on both measures. **Neither whole-question variant qualifies for default use.** The next useful evidence would be independent judgments on implied answers and conflicting policies. Any further development needs a fresh test.

## How to interpret the numbers

The two studies used disjoint sites and the same [selection procedure](../tools/independent_panel.py). The first checked 140 prior domains and 2,335 normalized question signatures. The second checked 158 domains and 2,426 signatures. We also screened for shared four-word sequences and word-set similarity of at least 75% against available question texts and earlier selections. We did not change thresholds or replace cases after inference. Source fingerprints matched a second public fetch. Both input orders reproduced the decisions. Dates, punctuation and formatting in the captured HTML may change.

These are public English FAQ entries with project judgments. They are new within our evaluation history. Prior exposure during pretraining cannot be ruled out. The passage combinations and withdrawals are simulations. The same question appears in multiple settings, so presentations are dependent. Every suggestion counts, including uncertain ones. Only sufficient evidence earns credit. Only an all-insufficient presentation earns credit for an operator request. Silence earns nothing. The 95% goal is a project target. These measures do not establish lift detection accuracy, passenger safety or staff time savings.

## Reproduce the results

```sh
python -B tools/review_parts.py --example N31 --withdraw orchard04
python -B tools/review_parts.py --example N49 --withdraw m01
python -B tools/coverage_audit.py
python -B tools/coverage_eval.py
python -B tools/policy_eval.py
```

No credentials, downloaded models or network access are needed for these commands. N31 connects two platform directions to two different references. Withdrawing the northbound line leaves the earlier southbound reference visible even though the stricter single-line comparison abstains. In N49 both required lines were retrieved, but the local split reader finds only the fare desk. The Boston demo uses the recorded search results and saved citations. It does not imply the experimental reader resolved both parts.

Use `--online` on either evaluation script to restore current public text and replay saved scores. The script stops on a source mismatch. Use `--local artifacts` on the audit with the matching original captures and earlier archives to check selection and both orders. Raw pages and participant data are excluded from Git.

For new text, install the [four local readers](answer-gap-review.md) and run `python tools/get_topics.py` once. It verifies the pinned files for [BGE-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) from the model publisher. The [encoder](../topic_similarity.py) compares normalized first-token vectors. Cosine similarity is a topic signal, never proof of a policy. Use `--models artifacts/semantic-models` with a source option on either evaluation script to repeat CPU inference.

```sh
python -B tools/review_parts.py --stdin --models artifacts/semantic-models
```

Supply a [draft JSON object](semantic-review.md) on standard input and use non-sensitive IDs. The original editor result is in `review`. The experimental map preserves the earlier whole-question result and suggests IDs for individual parts. Check shared conditions manually. Add `--withdraw ID` to preview a removal, or `--compare-policy` to inspect the two unsuccessful whole-question variants. No option publishes text or edits saved reviews.
