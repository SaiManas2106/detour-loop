# Is the rider asking why, what to bring or how much?

A ticket desk has an explanation for a bicycle surcharge, a quote of 30 SEK and a list of documents. An editor selects the explanation. That is a useful source for **why the charge exists**. For **how much**, the editor should also inspect the quote. The charge alone cannot establish what the passenger must show.

Try these fictional cases offline from the repository root. The first two commands keep the selection fixed and change the question.

```sh
python -B tools/review_question.py --example reason --select purpose
python -B tools/review_question.py --example cost --select purpose
python -B tools/review_question.py --example requirements --select checklist
```

The [practice record](../data/semantic-role-demo.json) contains three fictional lines and the two local models' scores. It contributes zero observations to the public tests. The editor sees candidate evidence, unresolved details and any trip conflict. Nothing here approves a bulletin or certifies travel.

## What held up on new questions?

**One more insufficient answer was caught. All earlier useful warnings survived. False prompts were unchanged.** The 95% precision goal remains open. This test measures an editor's prompt to recheck a proposed answer. It does not measure elevator recognition, Pinecone ranking or human time saved.

| Frozen comparison | Clear pairs | Useful prompts | False prompts | Misses | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| Initial sites, trip policy | 95 | 67 | 13 | 28 | 83.8% | 70.5% |
| Initial sites, requested fact | 95 | 67 | 13 | 28 | 83.8% | 70.5% |
| Follow-up sites, trip policy | 80 | 47 | 10 | 33 | 82.5% | 58.8% |
| Follow-up sites, requested fact | 80 | 47 | 10 | 33 | 82.5% | 58.8% |
| **Follow-up sites, revised check** | **80** | **48** | **10** | **32** | **82.8%** | **60.0%** |

Each row compares two proposals per question. A useful prompt challenges an insufficient answer, a false prompt interrupts a direct answer. Precision counts useful prompts among all prompts. Recall counts challenged insufficient answers among all insufficient ones. The comparison is within each set of sites. The later set has different questions and a different baseline. On the follow-up, only Hannon row 19 changed. A question about a seat belt requirement prompted the editor to compare the actual rule with a passage about refunds. The earlier passage stayed in view. [Hannon Coach FAQ](https://hannoncoach.com/belfast-glasgow-faqs/)

| Main request on the follow-up | Eligible | Useful before → after | False before → after |
|---|---:|---:|---:|
| Explanation | 1 | 1 → 1 | 0 → 0 |
| Requirement | 9 | 4 → 5 | 1 → 1 |
| Cost or fee | 11 | 9 → 9 | 3 → 3 |
| Other | 59 | 33 → 33 | 6 → 6 |

The 21 focused pairs achieved 15/19 precision (78.9%) and 15/21 recall (71.4%). One explanation is too little to judge transfer. The 73 eligible initial-position pairs showed no change. The new hit came from the seven eligible extras selected in advance by the topic screen. As a sensitivity check, counting all determinate passage labels including those in excluded pairs yields 55/93 insufficient answers flagged (previously 54/93) and 13/98 direct answers flagged under both policies. Five passages remain uncertain.

## Why keep the missing-detail warnings?

Of the 48 useful prompts, 32 came from comparisons alone, three combined a comparison with a detail warning and **13 relied on a detail warning alone**. All ten false prompts involved only detail checks. Silencing that whole group would leave 35 of 80 insufficient answers flagged (43.8% recall). This is a retrospective breakdown. It cannot establish the performance of a new policy.

| False prompt source | One-based case IDs | What went wrong |
|---|---|---|
| Price or fee | hokuto-12, hannon-1, hannon-16 | Eligibility or inclusion can be answered without quoting an amount. |
| Booking or payment | shuttle-12, sit-9, hannon-9, hannon-12 | A missing card, a problem with an earlier booking or a release window became a demand for a different fact. |
| Capacity or clock time | sit-3, sit-15 | The question concerned timing. A relative lead time can be useful even without a clock reading. |
| Lost property | shuttle-5 | The contact instructions used different words for a left item. |

At 48 useful prompts, no more than two false prompts would meet the precision threshold. A new test should distinguish inclusion from amount and separate the circumstances of a request from the required action. Preserve explicit constraints and test the reverse proposal on fresh operators. Rechecking these ten examples would only establish regression coverage.

## Protection against overfitting

1. The [first plan](request-plan.md) and [implementation](https://github.com/SaiManas2106/detour-loop/commit/b0605d8) were frozen before choosing six new pages. The [key and scorer](https://github.com/SaiManas2106/detour-loop/commit/96ffac2) preceded inference. All 108 questions were scored. Thirteen pairs lacked one clear direct and one clear insufficient answer. [Fingerprints](../data/request-panel.json) · [Key](../data/request-key.json) · [Results](../data/request-scores.json)
2. After seeing that null result, we treated all 108 as development data. The [second plan](answer-plan.md) and [revised check](https://github.com/SaiManas2106/detour-loop/commit/ff2774e) preceded the next six pages. The [second key and scorer](https://github.com/SaiManas2106/detour-loop/commit/56fadd2) preceded fresh inference. All 98 questions were scored. Eighteen pairs did not meet the eligibility rule. [Fingerprints](../data/answer-panel.json) · [Key](../data/answer-key.json) · [Results](../data/answer-scores.json)
3. This version cut false prompts from 11 to 7 on 144 earlier clear FAQ pairs and from 13 to 1 on the 95 reused pairs. That second figure would give 98.7% precision **on development data**. The second blind test showed no such reduction. Keep this option experimental.
4. Earlier practice checks cover 145 fictional questions, 290 initial views and 1,704 single-line selections. The existing prompts and sources were preserved. All 48 constructed condition tests retained their useful warnings. The local model weights, original condition policy, search index and lift reader stayed fixed.

These are published English FAQs. The questions were new to the project comparisons after normalized deduplication against 882 then 990 previous questions. They could have appeared in model pretraining. The coding assistant assigned these labels before scoring. There was no independent human adjudication. Each rival is a BM25 retrieval from the same operator. Repeated answers, shared operators and a deliberately balanced two-proposal setup limit any inference about live prevalence. No volunteer responses entered these tests.

## Original sources

| Initial sites | Follow-up sites |
|---|---|
| [COTA](https://cota.com/contact/faq/) | [Community Transit](https://www.communitytransit.org/questions) |
| [First Bus](https://www.firstbus.co.uk/york/tickets/ways-pay-faqs) | [GO Airport Shuttle](https://gowithus.com/faqs/) |
| [Bahamas Ferries](https://bahamasferries.com/faq/) | [Hokuto Kotsu](https://www.hokto.co.jp/en/faq/) |
| [Catalina Express](https://catalinaexpress.com/faq/) | [Airport Shuttlebus](https://airportshuttlebus.com.au/faqs/) |
| [Puerto Rico Ferry](https://www.puertoricoferry.com/faq-english/) | [SIT Bus Shuttle](https://www.sitbusshuttle.com/en/faq-frequently-asked-questions/) |
| [Shepler’s Ferry](https://www.sheplersferry.com/travel-faqs/) | [Hannon Coach](https://hannoncoach.com/belfast-glasgow-faqs/) |

## Verify or try the editor

```sh
python -B tools/request_eval.py
python -B tools/answer_eval.py
python -B tools/request_audit.py
python -B -m unittest discover -s tests -p "test_request*.py"
python -B tools/citation_desk.py --intent
```

The first two commands recount the recorded flags and list errors. Each row has two score pairs and two flag arrays, published proposal first. The first study orders flags as trip policy and requested fact. The second appends the revised check. The audit verifies the pinned records, retained evidence, all determinate follow-up labels and fictional examples. The default editor remains unchanged. In `--intent` mode, an unchanged selection at the same open question reuses the visible warning. The separate confirmation still applies. A different selection or reopened question gets a fresh check. A simultaneous withdrawal prevents a stale save.

To reconstruct the text, append `--online` to either evaluation command. This requests only public pages and rejects fingerprint drift. Add `--models artifacts/semantic-models` with the [local model setup](semantic-review.md) to recompute scores on the CPU. Both original downloads and a second CPU run reproduced the recorded decisions. The repository excludes raw operator pages, model weights and private reviews. For maintainers with all original HTML snapshots, `python -B tools/request_audit.py --local artifacts` also replays development results and identifies false prompt sources.

For private input, add `--intent` to [the local JSON workflow](semantic-review.md). Only opaque IDs and review information are returned. The public Boston replay, historical figures and default citation workflow have not changed.
