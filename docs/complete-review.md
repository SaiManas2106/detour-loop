# Which answers can we recover without hiding useful evidence?

A [coach operator](https://2tservices.co.uk/uk/faq-uk) explains that a large group may require multiple vehicles. That answers a question about hiring more than one, even though it never starts with a direct yes. A [bus company](https://www.trinity-bus.com/faq.html) describes submitting a booking through WhatsApp. That procedure also answers whether the channel is available. The earlier withdrawal filter suppressed both indirect answers when the original replies disappeared.

**Decision.** Keep the new reader optional. It recovered four valid suggestions and six correct requests for evidence across the main comparison. All previous correct suggestions and requests survived. It did not improve the number of indirect answers found or fix the 13 suggestions on clear gaps. This is a test of English passenger questions, separate from transit outage detection and the [Pinecone exercise](fact-desk.md).

## What we measured

[Plan and implementation](https://github.com/SaiManas2106/detour-loop/commit/b1f4036) → [questions and labels locked before scoring](https://github.com/SaiManas2106/detour-loop/commit/4b62c3b) → [saved outputs](../data/complete-scores.json).

The first eight qualifying sites after exclusions yielded 73 questions and 219 passages. Each question had its published reply and two plausible alternatives from the same site. The study excluded earlier websites, exact question and passage matches across ten recent panels, and similar question wording using the [archived history](../tools/complete_history.py). We re-fetched all eight and reproduced the saved choices in both ID orders. Project labels were fixed before scoring. They have not been independently adjudicated. Unseen means new to these project evaluations. Pretraining exposure, operator affiliations and similar templates remain possible.

Each question contributes two related presentations to the main test. Show the posted answer with a nearby passage, then show two nearby passages without that answer. Of 146 presentations, 80 contained a sufficient answer, 61 had a clear gap and five were uncertain. Uncertain suggestions count against precision. Only an explicit request on a clear gap earns credit. The two decisions for each question are dependent.

| Main comparison | Earlier reader | With independent reading |
|---|---:|---:|
| Valid suggestions / suggestions | 57/80 | 61/84 |
| Answerable cases found | 57/80 | 61/80 |
| Correct requests / requests | 29/35 | 35/41 |
| Clear gaps explicitly flagged | 29/61 | 35/61 |
| Suggestions on clear gaps | 13/61 | 13/61 |
| Sufficient indirect choices found | 9/27 | 9/27 |
| Deferred decisions | 31 | 21 |

Suggestion precision rose from 71.25% to 72.62% and recall from 71.25% to 76.25%. Request precision rose from 82.86% to 85.37%. Removing any one site left at least three new valid suggestions and four new correct requests. It did not bring either precision measure to the 95% project target.

| Setting | Earlier valid / shown | New valid / shown | Earlier found / possible | New found / possible |
|---|---:|---:|---:|---:|
| Posted reply and one alternative | 51/56 | 55/60 | 51/68 | 55/68 |
| Two alternatives only | 6/24 | 6/24 | 6/12 | 6/12 |
| All three, separate check | 45/52 | 51/58 | 45/68 | 51/68 |

## Why the bottleneck persists

The earlier reader can prefer the best of two weak passages. Removing the posted answer exposes this. In the two-alternative setting, 18 of 24 suggestions lacked clear support. The [new local reading](../complete_answer.py) considers each passage separately before combining it with five CPU signals. It recovered, for example, the [Austin train’s climate-control answer](https://austinsteamtrain.org/make-reservations/frequently-asked-questions/). In contrast, a [transfer operator’s vehicle class details](https://www.rapidairporttransfers.co.uk/faq) did not establish wheelchair access. The comparison correctly changed a deferral into a request for evidence there.

The independent Llama reader alone selected 29 passages, of which 26 were sufficient. It found only 26 of 81 sufficient passages. Of 19 distinct, valid indirect passages it called 12 partial, six unrelated and one a direct answer. It never used its indirect label. A mandatory positive vote would discard substantial evidence. The combination preserves the earlier selection in most disagreements. Its remaining false suggestions are the price of that choice.

As a separate retrospective check we reran the [earlier withdrawal safeguard](replacement-review.md) on the same passages. It reduced unsupported suggestions from 13 to eight, but lost the two indirect successes described above. It made 55 correct suggestions out of 73 and found 55 of 80 answerable cases. We did not combine the two experiments after inspecting these outcomes.

**Next experiment.** Require the reader to identify the requested fact and point to the exact supporting words. Compare a complete implication with a passage that omits one necessary condition. Keep the whole question available to resolve references. Freeze that comparison on development data, then test on new sites with independently checked labels. Keep reader disagreements visible until it can distinguish both cases without losing earlier successes.

## Reproduce

```sh
python -B tools/complete_audit.py
python -B tools/complete_eval.py
python -B tools/complete_eval.py --online
```

The first two commands use only the [source manifest](../data/complete-sources.json), [project judgments](../data/complete-key.json), saved scores and repository files. The third reads the eight public pages, checks text fingerprints and recomputes decisions from the recorded model outputs. It stops on drift. With the original local snapshots, `python -B tools/complete_audit.py --local artifacts` also repeats selection and the retrospective comparison.

For a new local question with the existing CPU models and the [pinned Llama 3.2 3B model](../local_reader.py) already running on loopback port 23187 with cloud disabled, use `python -B tools/fact_desk_reader.py --stdin --models artifacts/semantic79`. Pass JSON with a `question` and a `lines` object mapping IDs to text. All supplied lines are checked. The comparison reports IDs and judgments. It never publishes or approves an answer. The recorded run used Ollama 0.40.22 and Q4_K_M. No model weights or raw FAQ copies are included.
