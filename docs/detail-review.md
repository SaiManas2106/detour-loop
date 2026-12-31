# When should the editor keep a warning?

A rider has a discount code. A sentence about the checkout field can tell them how to use it. It cannot tell them where to find it or how much they will save.

## Try it offline

From the repository root, run these commands against one [fictional ticket desk](../data/semantic-detail-demo.json). Each example uses recorded scores from the same two local models. No API key, account or model download is needed.

```sh
python -B tools/review_question.py --example locate --select checkout
python -B tools/review_question.py --example locate
python -B tools/review_question.py --example redeem
python -B tools/review_question.py --example price
python -B tools/review_question.py --example payment
```

1. **Wrong step.** The checkout line leaves the location unresolved. Check the directory line.
2. **Location.** The directory identifies where the code appears. The incidental price warning goes away.
3. **Redemption.** The checkout line shows where to enter the code.
4. **Amount.** The same checkout line contains no saving amount. Keep the warning.
5. **Payment.** Showing a student card does not establish that the driver accepts a credit card.

The [optional local editor](../tools/review_question.py) and [private desk](../tools/citation_desk.py) use this check with `--intent`. Every change of evidence still needs human review. The presentations explain what to check when the original cue was triggered by a generic fare word. The old cue remains available in the JSON response when unresolved. The [earlier fare experiment](fare-review.md) remains a separate comparison. The public Boston replay, model weights, search index and lift reader are unchanged.

## What changed on new questions?

**One fewer false prompt. No earlier useful prompt lost. Precision remains below 95%.** The [new rule](../detail_review.py) can retire an incidental warning only if the selected passage addresses every pending cue and both models strongly prefer it to every alternative. It uses the [existing margin rule](../semantic_review.py). Multiple selections, a missing rival or an unresolved independent warning block the change. The rule cannot create a new warning, so it cannot recover existing misses.

We selected 94 published English FAQ questions from eight new domains. They were absent from the 1,289 earlier normalized project questions. We cannot check exposure during model pretraining. The [decision and sampling plan](https://github.com/SaiManas2106/detour-loop/commit/4e64cce) preceded source selection. The [282 passage judgments](https://github.com/SaiManas2106/detour-loop/commit/a713fed) preceded scoring. These are project-assigned labels without independent human review.

| Sample | Clear pairs | Useful prompts | False prompts | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| Topic screen, earlier editor | 55 | 33 | 9 | 78.6% | 60.0% |
| Topic screen, rank alone | 55 | 33 | 6 | 84.6% | 60.0% |
| **Topic screen, released check** | **55** | **33** | **8** | **80.5%** | **60.0%** |
| Controls, either editor | 24 | 11 | 1 | 91.7% | 45.8% |
| All clear pairs, earlier editor | 79 | 44 | 10 | 81.5% | 55.7% |
| All clear pairs, released check | 79 | 44 | 9 | 83.0% | 55.7% |

The broad screen captured 62 questions. Seven screened pairs and eight of the 32 controls lacked a clear direct versus insufficient contrast. They remain in the records and the checks on individual answers. Every clear pair tests both selections. A warning on insufficient evidence is a hit. Precision counts hits as a share of warnings. Recall counts hits as a share of insufficient proposals. The 22 primary misses stayed missed.

| Main topic across the 79 clear pairs | Pairs | Hits, both checks | False prompts before → after |
|---|---:|---:|---:|
| Discount | 18 | 10 | 4 → 3 |
| Booking | 31 | 21 | 4 → 4 |
| Eligibility | 3 | 1 | 0 → 0 |
| Fare inclusion | 3 | 1 | 1 → 1 |
| Other | 24 | 11 | 1 → 1 |

The gain came from a single question about a student discount at [Seastreak](https://seastreak.com/what-to-know/faq/ticketing/). The answer established that the offer existed. Removing that site leaves both checks at 83.8% precision on the other 51 clear screened pairs. There is no evidence here of a broad improvement across operators.

## Why keep the stricter check?

We removed the published answer and left the two highest-ranking alternative answers from the same FAQ. For 81 questions neither alternative was sufficient. **Ranking alone lost an existing warning** when an answer about presenting a student card ranked higher for a question about card payment. [Airport Hopper](https://www.airporthopper.ie/faq)

| Neither alternative sufficient | Insufficient proposals | Warnings kept | Misses | Recall |
|---|---:|---:|---:|---:|
| Earlier editor | 162 | 51 | 111 | 31.5% |
| Rank alone | 162 | 50 | 112 | 30.9% |
| Released check | 162 | 51 | 111 | 31.5% |

This is a tougher coverage problem than choosing between a good and a bad answer. A quiet result cannot establish that the draft is sufficient. The next priority is detecting an absent answer while retaining the false-prompt protections. A new test will need fresh questions.

The editor also preserved all 104 previous warnings on 175 insufficient proposals with all three answers in view. Reversing line order and local IDs reproduced all 658 decisions across the three settings. These are repeated measurements on the same questions. Do not pool them. On the 488 previously reviewed clear public pairs used during development, false prompts fell from 51 to 36 while all 286 useful prompts survived. Development performance is separate from the new test.

## Verify the numbers

```sh
python -B tools/detail_audit.py
python -B tools/detail_eval.py
python -B -m unittest discover -s tests -p "test_detail*.py"
```

The offline [audit](../tools/detail_audit.py) checks source and result fingerprints, the release rule, the stricter 95% target, the four examples and 1,994 earlier practice selections. The [scorer](../tools/detail_eval.py) reports operator, topic, control and alternative results. In [the score file](../data/detail-scores.json) each decision lists the previous editor, rank alone and the released check in that order. Each [key](../data/detail-key.json) lists the published answer and the first and second BM25 alternatives. D means direct, I insufficient and U uncertain.

Add `--online` to the scorer to refetch the eight public pages and check fingerprints against the [locked manifest](../data/detail-panel.json). Add `--models artifacts/semantic79` to recompute the two scores using the original [local models](semantic-review.md). Reconstruction stops if a source changes. The audit also accepts `--local artifacts` with the original local archives. The repository excludes raw FAQ pages, credentials and model weights.

### Public sources

- The [DC Low-Income Fare Trial](https://www.liftfaqs.dc.gov/) describes a historical program. [Airport Hopper](https://www.airporthopper.ie/faq) and [Peak 1 Express](https://www.mountainshuttle.com/planning-your-trip/faq/) cover shuttle travel.
- [Hovertravel](https://www.hovertravel.co.uk/faqs/on-the-day-travel-planning/), [Hy-Line Cruises](https://www.hylinecruises.com/faqs/) and [Seastreak](https://seastreak.com/what-to-know/faq/ticketing/) cover ferry and hovercraft services.
- [Swanage Railway](https://www.swanagerailway.co.uk/faqs) and ticket seller [AlaskaTrain.com](https://www.alaskatrain.com/faq/) cover rail journeys. These published examples are evidence for the test only and must not be used as live travel advice.
