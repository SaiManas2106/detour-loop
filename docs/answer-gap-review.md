# When a good match still leaves the question open

A traveler asks if a shuttle provides child seats. Take away the passage about those seats and a booking instruction becomes the leading candidate. The fourth model caught that error. On a question about keeping passengers informed it introduced a different one, suggesting a seating restriction. Both count.

**Decision** Keep the [two new checks](../answer_gap.py) in a local comparison. The cheaper check caught 13 extra gaps and retained every previous success on these questions. Both checks left 32 unsupported suggestions after withdrawal. The larger one also lost useful answers. Neither met the [release criteria](answer-gap-plan.md). The default editor, its prompts and saved citations are unchanged.

## What worked

Remove the published answer and present the two closest other passages. On 103 questions both passages were insufficient, on seven a useful answer remained and on one the evidence was uncertain. A request asks an editor to verify the answer with the operator. An abstention leaves the question open and earns no detection credit.

| Reader | Correct requests / requests | Gaps caught / gaps | Unsupported suggestions on gaps | Silent on gaps | Useful suggestions / suggestions | Useful found / available |
|---|---:|---:|---:|---:|---:|---:|
| [Previous](passage-support-review.md) | 24/25 (96.0%) | 24/103 (23.3%) | 32 | 47 | 3/37 | 3/7 |
| Compact | 37/38 (97.4%) | 37/103 (35.9%) | 32 | 34 | 3/37 | 3/7 |
| Four models | 36/37 (97.3%) | 36/103 (35.0%) | 32 | 35 | 3/37 | 3/7 |

The compact check only changes an abstention when every passage has three negative scores and low estimated support. It recovered 13 silent gaps with no new false requests here. The fourth model recovered 11 silent gaps and stopped one bad suggestion, then made a different unsupported suggestion. This is a deliberately difficult simulation with an unusually high share of missing answers.

## What broke when the published reply was available

Pair that reply with its closest rival. Seven questions still had no sufficient answer. All methods missed those seven gaps, including replies that only pointed elsewhere or covered part of a question. Even an official reply can omit the requested fact.

| Reader | Correct requests / requests | Gaps caught | Unsupported suggestions on gaps | Suggestion precision | Suggestion recall |
|---|---:|---:|---:|---:|---:|
| Previous | 0/5 | 0/7 | 4 | 71/81 (87.7%) | 71/101 (70.3%) |
| Compact | 0/8 | 0/7 | 4 | 71/81 (87.7%) | 71/101 (70.3%) |
| Four models | 0/9 | 0/7 | 4 | 67/77 (87.0%) | 67/101 (66.3%) |

The fourth model lost useful passages on bus frequency, age-based fares, seat choices and weather. It preserved every previous correct request. With all three passages present, it lost three useful suggestions and gained two. Suggestion precision and recall were 59/70 and 59/102, compared with 60/70 and 60/102 for each other reader. All three missed all seven gaps, suggested a line on four of those gaps and made 3, 6 and 7 false requests respectively.

## Did either method meet both 95% targets?

The planned stress test pools the two **two-passage** presentations above. Each question appears twice. These are 222 decisions on 111 questions, with 108 answerable presentations, 110 gaps and four uncertain cases. A suggestion of an uncertain passage counts against precision. Only requests on clear gaps earn credit.

| Reader | Request precision | Missing-answer recall | Suggestion precision | Suggestion recall |
|---|---:|---:|---:|---:|
| Previous | 24/30 (80.0%) | 24/110 (21.8%) | 74/118 (62.7%) | 74/108 (68.5%) |
| Compact | 37/46 (80.4%) | 37/110 (33.6%) | 74/118 (62.7%) | 74/108 (68.5%) |
| Four models | 36/46 (78.3%) | 36/110 (32.7%) | 70/114 (61.4%) | 70/108 (64.8%) |

For the compact check, removing each site in turn left stress request precision between 78.6% and 84.2% and suggestion precision between 60.0% and 65.1%. With four models those ranges were 76.2–84.2% and 58.8–63.7%. The mix of answerable and unanswerable drafts matters. No overall 95% claim is supported.

On the 53 conditional questions in the stress test, the previous reader, compact and full methods caught 7, 13 and 15 of 49 gaps. They kept 32, 32 and 30 of 53 available answers. All found only three of seven indirect answers in the stress test. The separate default editorial warning scored 45/53 precision and 45/95 recall on clear pairs. It asks about the selected line, a different task.

## Why a replacement needs review

The prior reader selected 19 of the 32 unsupported passages because they beat a weaker alternative despite low absolute support. The same rule found 15 useful answers in the published pairs. The fourth model gave 21 of the 32 unsupported passages a negative score and also scored 18 useful published-pair suggestions negatively. Either blanket veto would discard useful evidence.

The withdrawal preview flags a line that becomes a suggestion only after removal. Across the previous and compact methods this identified the same 31 lines, including 27 of the 32 unsupported suggestions on clear gaps, another insufficient passage on an answerable question and three useful ones. This is a cue for manual review. All errors remain in the totals. A replay checked 111 withdrawals and 777 individual selections without changing the existing review.

## How independent was this test?

[Rule frozen before sourcing](https://github.com/SaiManas2106/detour-loop/commit/6854e12) · [Key sealed before scoring](https://github.com/SaiManas2106/detour-loop/commit/39a0f54) · [Public sources and sample](../data/gap-sources.json) · [Judgments](../data/gap-key.json)

- The [screen](../tools/independent_panel.py) retained 111 unedited English FAQ questions from 343 eligible entries on 12 new sites. Two other sites blocked access and two lacked enough qualifying questions. The same 211 distinct passage texts can recur across the 333 question–passage judgments. We marked 109 sufficient, 220 insufficient and four uncertain before scoring. These are project labels without independent human review.
- We checked 116 prior domains and 2,116 earlier normalized questions. Against 1,462 available earlier texts the new questions shared no four-word sequence. Highest word-set similarity was 71.4%, below the fixed 75% cutoff. Wording checks cannot exclude every paraphrase or exposure during model pretraining.
- City Sightseeing and SuperShuttle have similarly named sites in earlier studies. In a separate sensitivity check excluding both, the compact reader caught 32/85 gaps after withdrawal against the prior 21/85. Unsupported suggestions stayed at 26. The main results include all sites. This measures new questions and domains. It cannot establish independent corporate ownership.
- The fourth check uses [Qwen3-Reranker-0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B) via a [pinned CPU conversion](https://huggingface.co/thomasht86/Qwen3-Reranker-0.6B-int8-ONNX). It scores the complete question and passage against an explicit instruction. The decision rules were explored on earlier data. No model or threshold was adjusted using this panel. The recorded test covers local reading and simulated removal, without live Pinecone retrieval or a measurement of passenger outcomes.

## Reproduce the comparison

No model, sign-in or connection is needed to recount the [recorded decisions](../data/gap-scores.json) or try the [fictional examples](../data/semantic-gap-demo.json).

```sh
python tools/inspect_gaps.py --example bike
python tools/inspect_gaps.py --example bike --omit-answer
python tools/inspect_gaps.py --example receipt --omit-answer
python tools/gap_audit.py
python tools/gap_eval.py
```

The bike example goes from a supporting passage to an explicit request. In the receipt example the full reader abstains after removal. Silence still requires manual review.

- With `--online` the [evaluation](../tools/gap_eval.py) downloads the original FAQs and checks their fingerprints and the two passage orders against the saved scores. Page edits can prevent reconstruction. Add `--models artifacts/semantic-models` for new inference.
- With `--local artifacts` the [audit](../tools/gap_audit.py) also reproduces selection, the 111 withdrawal previews and all 777 single-line editor reviews. It needs the matching `faq94-SITE.html` copies and earlier [archived inputs](passage-support-review.md#verify-locally). Raw pages are excluded from Git.
- For a new [private draft](semantic-review.md), use a compatible local Python 3.12 environment. The first three setup commands install the earlier dependencies and models. The fourth downloads another 610 MB of pinned files for the full check. Skip it and pass `--compact` to compare only the previous reader and the three-model control.

```sh
python -m pip install --only-binary=:all: -r requirements-semantic.txt
python tools/get_semantic_models.py
python tools/get_answer_reader.py
python tools/get_passage_judge.py
python tools/inspect_gaps.py --stdin --models artifacts/semantic-models
python tools/inspect_gaps.py --stdin --models artifacts/semantic-models --withdraw rack
```

Each of the last two commands takes a JSON object on standard input. Supply non-sensitive IDs. Substitute an unselected ID from your draft for `rack` and leave at least two other passages. The [preview](../tools/inspect_gaps.py) recomputes the comparison using only remaining scores. It flags newly suggested lines, never changes the selection and sends no text over the network. Missing scores or an overlong input to the fourth model leave the comparison unavailable. The script returns a nonzero exit code for incomplete comparisons. No command approves a travel instruction.
